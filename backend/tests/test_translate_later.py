from app.engine import nlu
from app.models import Alert, Call, Patient, Symptom
from app.seed import seed
from app import clock
from app.services import translate_later


def test_fills_missing_translations_and_alert_text(db, monkeypatch):
    seed(db)
    p = db.query(Patient).filter_by(name="Kamla Sharma").one()
    c = Call(patient_id=p.id, direction="outbound", slot="morning", status="in_progress", attempt=1, state={}, transcript=[])
    db.add(c); db.commit()
    db.add(Symptom(patient_id=p.id, call_id=c.id, name="dizziness", kind="side_effect", quote="chakkar aata hai isse", created_at=clock.now()))
    db.add(Alert(patient_id=p.id, call_id=c.id, priority="high", type="side_effect",
                 message='Amlodipine missed — reports dizziness: "chakkar aata hai isse"', created_at=clock.now()))
    db.commit()
    monkeypatch.setattr(nlu, "translate", lambda text, lang: "It makes me dizzy")
    translate_later.run(db, c.id)
    s = db.query(Symptom).filter_by(call_id=c.id).one()
    assert s.quote_en == "It makes me dizzy"
    assert '"It makes me dizzy"' in db.query(Alert).filter_by(call_id=c.id).one().message


def test_no_translation_leaves_rows_untouched(db, monkeypatch):
    seed(db)
    p = db.query(Patient).first()
    c = Call(patient_id=p.id, direction="inbound", status="in_progress", attempt=1, state={}, transcript=[])
    db.add(c); db.commit()
    db.add(Symptom(patient_id=p.id, call_id=c.id, name="knee_pain", kind="concern", quote="ghutne mein dard", created_at=clock.now()))
    db.commit()
    monkeypatch.setattr(nlu, "translate", lambda text, lang: None)
    translate_later.run(db, c.id)
    assert db.query(Symptom).filter_by(call_id=c.id).one().quote_en is None
