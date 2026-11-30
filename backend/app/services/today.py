from app import clock
from app.models import DoseEvent, Medicine

SLOTS = ["morning", "evening"]


def today_status(db, patient_id: int) -> list[dict]:
    today = clock.now().date()
    meds = db.query(Medicine).filter_by(patient_id=patient_id, active=True).all()
    events = {(e.medicine_id, e.slot): e for e in db.query(DoseEvent).filter_by(patient_id=patient_id, date=today)}
    out = []
    for slot in SLOTS:
        for m in meds:
            if slot not in (m.times or []):
                continue
            e = events.get((m.id, slot))
            out.append({"medicine_id": m.id, "brand": m.brand, "slot": slot,
                        "status": e.status if e else "pending", "reason": e.reason if e else None})
    return out
