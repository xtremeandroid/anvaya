from app.models import Medicine
from app.seed import seed
from app.services import stock


def test_forecast_low_stock(db):
    seed(db)
    amlo = db.query(Medicine).filter_by(brand="Amlodipine").one()
    f = stock.forecast(amlo)
    assert f["days_left"] == 4
    assert f["low"] is True


from app.models import Alert, Call, Patient
from app.services import retries


def test_three_misses_alert(db):
    seed(db)
    p = db.query(Patient).first()
    for _ in range(3):
        c = Call(patient_id=p.id, direction="outbound", slot="morning", status="ringing", attempt=1, state={}, transcript=[])
        db.add(c)
        db.commit()
        retries.register_miss(db, c)
    assert db.query(Alert).filter_by(patient_id=p.id, type="missed_calls").count() == 1
