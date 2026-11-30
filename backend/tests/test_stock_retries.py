from app.models import Medicine
from app.seed import seed
from app.services import stock


def test_forecast_low_stock(db):
    seed(db)
    amlo = db.query(Medicine).filter_by(brand="Amlodipine").one()
    f = stock.forecast(amlo)
    assert f["days_left"] == 4
    assert f["low"] is True
