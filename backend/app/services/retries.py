from datetime import timedelta

from app import clock
from app.models import Alert, Call

RETRY_OFFSETS = [15, 30]  # minutes after 1st and 2nd miss
MAX_MISSES = 3


def schedule_retry(db, patient_id: int, slot: str | None, minutes: int, attempt: int = 1, state: dict | None = None) -> Call:
    c = Call(patient_id=patient_id, direction="outbound", slot=slot, status="scheduled",
             scheduled_at=clock.now() + timedelta(minutes=minutes), attempt=attempt, state=state or {}, transcript=[])
    db.add(c)
    db.flush()
    return c


def _misses_today(db, patient_id: int, slot: str | None) -> int:
    start = clock.now().replace(hour=0, minute=0, second=0, microsecond=0)
    q = db.query(Call).filter(Call.patient_id == patient_id, Call.status == "missed", Call.slot == slot,
                              Call.ended_at >= start)
    return q.count()


def register_miss(db, call: Call, outcome: str = "no_answer") -> Call | None:
    """Mark an unanswered call; schedule +15 then +30 retries; alert caregivers after 3 misses."""
    call.status = "missed"
    call.outcome = outcome
    call.ended_at = clock.now()
    db.flush()
    n = _misses_today(db, call.patient_id, call.slot)
    nxt = None
    if n >= MAX_MISSES:
        db.add(Alert(patient_id=call.patient_id, call_id=call.id, priority="high", type="missed_calls",
                     message=f"{n} calls in a row went unanswered ({call.slot or 'check-in'}). Please check on them.",
                     created_at=clock.now()))
    else:
        nxt = schedule_retry(db, call.patient_id, call.slot, RETRY_OFFSETS[min(n, len(RETRY_OFFSETS)) - 1],
                             attempt=n + 1, state={k: v for k, v in (call.state or {}).items() if k == "recheck_meds"})
    db.commit()
    return nxt


def schedule_recheck(db, call: Call, medicine_ids: list[int], minutes: int = 20) -> Call:
    return schedule_retry(db, call.patient_id, call.slot, minutes, attempt=1, state={"recheck_meds": medicine_ids})
