def test_health(client):
    assert client.get("/health").json() == {"ok": True}


from app.models import Alert, DoseEvent, Medicine, Patient
from app.seed import seed


def test_seed_idempotent(db):
    seed(db)
    seed(db)
    assert db.query(Patient).count() == 2
    assert db.query(Medicine).count() == 6


def test_patients_list(client, db):
    seed(db)
    data = client.get("/patients").json()
    assert len(data) == 2
    kamla = next(p for p in data if p["name"] == "Kamla Sharma")
    amlo = next(f for f in kamla["forecast"] if f["brand"] == "Amlodipine")
    assert amlo["low"] is True


def test_today_status_pending(client, db):
    seed(db)
    kamla = db.query(Patient).filter_by(name="Kamla Sharma").one()
    today = client.get(f"/patients/{kamla.id}").json()["today"]
    assert today and all(t["status"] == "pending" for t in today)


def test_ack_alert(client, db):
    seed(db)
    a = db.query(Alert).filter(Alert.acknowledged_at.is_(None)).first()
    r = client.post(f"/alerts/{a.id}/ack").json()
    assert r["acknowledged_at"] is not None


def test_call_flow_over_api(client, db):
    seed(db)
    kamla = db.query(Patient).filter_by(name="Kamla Sharma").one()
    r = client.post(f"/patients/{kamla.id}/ring", params={"slot": "morning"}).json()
    inc = client.get(f"/patients/{kamla.id}/incoming").json()
    assert inc["id"] == r["id"]
    t = client.post(f"/calls/{r['id']}/accept").json()["turn"]
    assert t["line"].startswith("Namaste Sharma ji")
    t = client.post(f"/calls/{r['id']}/turn", data={"text": "baad mein"}).json()
    assert t["ended"] is True
