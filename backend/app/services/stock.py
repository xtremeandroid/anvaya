from datetime import timedelta

from app import clock
from app.models import Medicine

LOW_DAYS = 5


def doses_per_day(med: Medicine) -> int:
    return max(1, len(med.times or []))


def days_left(med: Medicine) -> float:
    return round(med.stock / doses_per_day(med), 1)


def decrement(db, med: Medicine, n: int = 1) -> None:
    med.stock = max(0, med.stock - n)
    db.add(med)


def forecast(med: Medicine) -> dict:
    d = days_left(med)
    runs_out = (clock.now().date() + timedelta(days=int(d))) if med.stock is not None else None
    return {
        "medicine_id": med.id, "brand": med.brand, "stock": med.stock,
        "days_left": int(d) if d == int(d) else d, "runs_out_on": runs_out, "low": d < LOW_DAYS,
    }
