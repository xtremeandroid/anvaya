"""Proactive daily calls. No cron: evaluated whenever the phone or dashboard polls (every few seconds)."""
from datetime import datetime, time, timedelta

from app import clock
from app.models import Call, Patient
from app.services import retries

RING_TIMEOUT = timedelta(minutes=2)   # unanswered ring -> missed -> retry +15/+30
DUE_WINDOW = timedelta(hours=2)       # don't start a morning call in the evening


def _slot_time(day, hhmm: str) -> datetime:
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(day, time(h, m))


def ensure_due_calls(db, p: Patient) -> Call | None:
    """Time out unanswered rings, start today's slot call when due. Returns the ringing call, if any."""
    now = clock.now()
    for c in db.query(Call).filter_by(patient_id=p.id, status="ringing").all():
        if c.scheduled_at and now - c.scheduled_at > RING_TIMEOUT:
            retries.register_miss(db, c)
    start_of_day = datetime.combine(now.date(), time.min)
    for slot, hhmm in (p.call_times or {}).items():
        t = _slot_time(now.date(), hhmm)
        if not (t <= now < t + DUE_WINDOW):
            continue
        exists = db.query(Call).filter(Call.patient_id == p.id, Call.direction == "outbound", Call.slot == slot,
                                       Call.scheduled_at >= start_of_day).first()
        if not exists:
            db.add(Call(patient_id=p.id, direction="outbound", slot=slot, status="ringing", attempt=1,
                        scheduled_at=now, state={}, transcript=[]))
    db.commit()
    return db.query(Call).filter_by(patient_id=p.id, status="ringing").order_by(Call.id.desc()).first()


def next_call(db, p: Patient) -> dict | None:
    now = clock.now()
    options = []
    retry = (db.query(Call).filter(Call.patient_id == p.id, Call.status == "scheduled")
             .order_by(Call.scheduled_at).first())
    if retry:
        options.append({"slot": retry.slot, "at": retry.scheduled_at, "kind": "retry", "attempt": retry.attempt})
    for day in (now.date(), now.date() + timedelta(days=1)):
        for slot, hhmm in (p.call_times or {}).items():
            t = _slot_time(day, hhmm)
            if t > now:
                options.append({"slot": slot, "at": t, "kind": "scheduled", "attempt": 1})
    return min(options, key=lambda o: o["at"]) if options else None
