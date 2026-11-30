from datetime import datetime, timedelta

from app import clock
from app.models import Alert, Call, Patient
from app.seed import seed
from app.services import scheduler


def _at(monkeypatch, hh, mm=0):
    t = clock.now().replace(hour=hh, minute=mm, second=0, microsecond=0)
    monkeypatch.setattr(clock, "now", lambda: t)
    return t


def kamla(db):
    seed(db)
    return db.query(Patient).filter_by(name="Kamla Sharma").one()


def test_rings_at_call_time(db, monkeypatch):
    p = kamla(db)
    _at(monkeypatch, 8, 1)
    c = scheduler.ensure_due_calls(db, p)
    assert c is not None and c.status == "ringing" and c.slot == "morning"
    assert scheduler.ensure_due_calls(db, p).id == c.id  # idempotent


def test_no_ring_before_time_or_long_after(db, monkeypatch):
    p = kamla(db)
    _at(monkeypatch, 7, 30)
    assert scheduler.ensure_due_calls(db, p) is None
    _at(monkeypatch, 13, 0)  # morning window (2h) passed, evening not yet
    assert scheduler.ensure_due_calls(db, p) is None


def test_unanswered_ring_becomes_missed_with_retry(db, monkeypatch):
    p = kamla(db)
    t = _at(monkeypatch, 8, 0)
    c = scheduler.ensure_due_calls(db, p)
    monkeypatch.setattr(clock, "now", lambda: t + timedelta(minutes=3))
    scheduler.ensure_due_calls(db, p)
    db.refresh(c)
    assert c.status == "missed"
    retry = db.query(Call).filter_by(patient_id=p.id, status="scheduled").one()
    assert retry.scheduled_at == t + timedelta(minutes=3 + 15)


def test_next_call(db, monkeypatch):
    p = kamla(db)
    _at(monkeypatch, 10, 0)
    n = scheduler.next_call(db, p)
    assert n["slot"] == "evening" and n["at"].hour == 20
    _at(monkeypatch, 21, 0)
    n = scheduler.next_call(db, p)
    assert n["slot"] == "morning" and n["at"].date() > clock.now().date()


def test_patient_api_has_treatment_fields(client, db):
    p = kamla(db)
    client.patch(f"/patients/{p.id}", json={"conditions": ["Type 2 diabetes"], "notes": "Take Amlodipine after breakfast"})
    d = client.get(f"/patients/{p.id}").json()
    assert d["conditions"] == ["Type 2 diabetes"] and d["notes"] == "Take Amlodipine after breakfast"
    assert "next_call" in d


def test_ring_now_reuses_a_call_that_is_already_ringing(client, db):
    seed(db)
    k = db.query(Patient).filter_by(name="Kamla Sharma").one()
    a = client.post(f"/patients/{k.id}/ring", params={"slot": "evening"}).json()
    b = client.post(f"/patients/{k.id}/ring", params={"slot": "evening"}).json()
    assert a["id"] == b["id"]
    assert db.query(Call).filter_by(patient_id=k.id, status="ringing").count() == 1


def test_answering_cancels_other_ringing_calls(client, db):
    """Scheduler's slot call + a manual 'Ring now' must not make the phone ring again after hang-up."""
    seed(db)
    k = db.query(Patient).filter_by(name="Kamla Sharma").one()
    auto = Call(patient_id=k.id, direction="outbound", slot="evening", status="ringing", attempt=1,
                state={}, transcript=[], scheduled_at=clock.now())
    manual = Call(patient_id=k.id, direction="outbound", slot="evening", status="ringing", attempt=1,
                  state={}, transcript=[], scheduled_at=clock.now())
    db.add_all([auto, manual]); db.commit()
    client.post(f"/calls/{manual.id}/accept")
    db.refresh(auto)
    assert auto.status == "completed" and auto.outcome == "superseded"
    assert client.get(f"/patients/{k.id}/incoming").json() is None
