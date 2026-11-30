from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from app import clock
from app.models import Alert, Call, DoseEvent, Medicine, Patient, Symptom


def _pct(taken: int, partial: int, scheduled: int) -> int:
    return int(100 * (taken + 0.5 * partial) / scheduled + 0.5) if scheduled else 0


def build(db, patient_id: int, days: int = 30) -> dict:
    p = db.get(Patient, patient_id)
    today = clock.now().date()
    start = today - timedelta(days=days)
    start_dt = datetime.combine(start, time.min)
    meds = db.query(Medicine).filter_by(patient_id=p.id, active=True).order_by(Medicine.id).all()
    events = db.query(DoseEvent).filter(DoseEvent.patient_id == p.id, DoseEvent.date >= start, DoseEvent.date <= today).all()

    by_med = defaultdict(Counter)
    reasons = Counter()
    for e in events:
        if e.date == today and e.status == "pending":
            continue
        by_med[e.medicine_id][e.status] += 1
        if e.status in ("missed", "partial") and e.reason:
            reasons[e.reason] += 1
    adherence, tot_t, tot_p, tot_s = [], 0, 0, 0
    for m in meds:
        c = by_med[m.id]
        sched = sum(c.values())
        adherence.append({"medicine_id": m.id, "brand": m.brand, "dose": m.dose, "purpose": m.purpose, "scheduled": sched,
                          "taken": c["taken"], "partial": c["partial"], "missed": c["missed"] + c["pending"],
                          "unclear": c["unclear"], "pct": _pct(c["taken"], c["partial"], sched)})
        tot_t, tot_p, tot_s = tot_t + c["taken"], tot_p + c["partial"], tot_s + sched

    syms = db.query(Symptom).filter(Symptom.patient_id == p.id, Symptom.created_at >= start_dt).order_by(Symptom.created_at).all()
    half = datetime.combine(today - timedelta(days=days // 2), time.min)
    grouped = defaultdict(list)
    for s in syms:
        if s.name != "concern":
            grouped[s.name].append(s)
    symptoms = []
    for name, items in grouped.items():
        recent = sum(1 for s in items if s.created_at >= half)
        older = len(items) - recent
        trend = "rising" if recent > older else "falling" if recent < older else "stable"
        symptoms.append({"name": name, "count": len(items), "first": items[0].created_at.date().isoformat(),
                         "last": items[-1].created_at.date().isoformat(), "trend": trend})
    symptoms.sort(key=lambda s: -s["count"])

    concerns, seen = [], set()
    for s in reversed(syms):
        if s.kind in ("concern", "side_effect") and s.quote and s.quote not in seen:
            seen.add(s.quote)
            concerns.append({"date": s.created_at.date().isoformat(), "quote": s.quote, "quote_en": s.quote_en})
    red = db.query(Alert).filter(Alert.patient_id == p.id, Alert.priority == "red", Alert.created_at >= start_dt).order_by(Alert.created_at).all()
    calls = db.query(Call).filter(Call.patient_id == p.id, Call.direction == "outbound", Call.scheduled_at >= start_dt,
                                  Call.status != "scheduled").all()
    return {
        "patient": {"id": p.id, "name": p.name, "age": p.age, "city": p.city, "language": p.language, "conditions": p.conditions, "notes": p.notes,
                    "caregivers": [f"{c.name} ({c.relation})" for c in p.caregivers]},
        "period": {"from": start.isoformat(), "to": today.isoformat()},
        "adherence": adherence,
        "overall_pct": _pct(tot_t, tot_p, tot_s),
        "missed_reasons": dict(reasons),
        "symptoms": symptoms,
        "red_flags": [{"date": a.created_at.isoformat(), "message": a.message,
                       "acknowledged_minutes": int((a.acknowledged_at - a.created_at).total_seconds() // 60) if a.acknowledged_at else None}
                      for a in red],
        "concerns": concerns[:6],
        "wellbeing": {"sleep_bad_days": len({s.created_at.date() for s in syms if s.name == "poor_sleep" or "sleep" in s.name}),
                      "appetite_bad_days": len({s.created_at.date() for s in syms if "appetite" in s.name})},
        "calls": {"scheduled": len(calls), "completed": sum(1 for c in calls if c.outcome in ("completed", "red_flag"))},
    }
