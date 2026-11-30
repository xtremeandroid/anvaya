from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import clock
from app.db import get_db
from app.models import Alert, Patient

router = APIRouter()
PRIO = {"red": 0, "high": 1, "normal": 2}


def alert_dict(a: Alert, names: dict) -> dict:
    return {"id": a.id, "patient_id": a.patient_id, "patient_name": names.get(a.patient_id), "call_id": a.call_id,
            "priority": a.priority, "type": a.type, "message": a.message, "created_at": a.created_at,
            "acknowledged_at": a.acknowledged_at}


@router.get("/alerts")
def list_alerts(patient_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Alert)
    if patient_id:
        q = q.filter_by(patient_id=patient_id)
    names = {p.id: p.name for p in db.query(Patient)}
    alerts = sorted(q.all(), key=lambda a: (a.acknowledged_at is not None, PRIO.get(a.priority, 3),
                                            -a.created_at.timestamp()))
    return [alert_dict(a, names) for a in alerts]


@router.post("/alerts/{aid}/ack")
def ack(aid: int, db: Session = Depends(get_db)):
    a = db.get(Alert, aid)
    if not a:
        raise HTTPException(404)
    if not a.acknowledged_at:
        a.acknowledged_at = clock.now()
        db.commit()
    return alert_dict(a, {})
