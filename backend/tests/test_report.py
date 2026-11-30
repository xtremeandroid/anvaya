from datetime import timedelta

from app import clock
from app.models import DoseEvent, Medicine, Patient
from app.seed import seed
from app.services import report


def test_adherence_pct(db):
    seed(db)
    p = db.query(Patient).filter_by(name="Kamla Sharma").one()
    m = db.query(Medicine).filter_by(patient_id=p.id, brand="Thyroxine").one()
    db.query(DoseEvent).filter_by(medicine_id=m.id).delete()
    d0 = clock.now().date()
    for i, st in enumerate(["taken", "taken", "partial", "missed"]):
        db.add(DoseEvent(patient_id=p.id, medicine_id=m.id, date=d0 - timedelta(days=i + 1), slot="morning", status=st))
    db.commit()
    row = next(r for r in report.build(db, p.id)["adherence"] if r["brand"] == "Thyroxine")
    assert row["scheduled"] == 4 and row["pct"] == 63


def test_report_seed_shape(db):
    seed(db)
    k = db.query(Patient).filter_by(name="Kamla Sharma").one()
    r = report.build(db, k.id)
    assert len(r["adherence"]) == 3
    assert r["missed_reasons"].get("side_effect", 0) >= 3
    assert any(c["quote_en"] for c in r["concerns"])
    l = db.query(Patient).filter_by(name="Lakshmi Iyer").one()
    assert len(report.build(db, l.id)["red_flags"]) == 1


def test_report_endpoint(client, db):
    seed(db)
    assert client.get("/patients/1/report").status_code == 200
