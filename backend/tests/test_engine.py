import pytest

from app.engine.call_engine import CallEngine
from app.models import Alert, Call, DoseEvent, Medicine, Patient, Symptom
from app.seed import seed
from app import clock


@pytest.fixture
def kamla(db):
    seed(db)
    return db.query(Patient).filter_by(name="Kamla Sharma").one()


def new_call(db, patient, slot="morning", direction="outbound"):
    c = Call(patient_id=patient.id, direction=direction, slot=slot, status="ringing", attempt=1, state={}, transcript=[])
    db.add(c)
    db.commit()
    return c


def run(db, call, answers):
    eng = CallEngine(db, call)
    turns = [eng.start()]
    for a in answers:
        assert not turns[-1].ended, f"ended early before {a!r}: {turns[-1].line}"
        turns.append(eng.handle(a))
    return turns


def med(db, p, brand):
    return db.query(Medicine).filter_by(patient_id=p.id, brand=brand).one()


def event(db, m):
    return db.query(DoseEvent).filter_by(medicine_id=m.id, date=clock.now().date(), slot="morning").one_or_none()


def test_happy_path(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "haan le li", "nahi li", "chakkar aata hai isse", "do din se",
                           "haan le li", "theek", "theek", "das", "haan", "haan"])
    assert turns[0].line.startswith("Namaste Sharma ji, main Anvaya. Subah")
    assert turns[1].line == "Metformin, safed gol goli, le li?"
    assert "Kyun reh gayi" in turns[3].line
    assert turns[4].line == "Kab se?"
    assert "Das goliyan. Sahi?" in turns[-3].line
    assert "chakkar ki wajah se" in turns[-2].line
    assert turns[-1].ended and turns[-1].line.endswith("Agli baat shaam 8 baje.")
    assert call.outcome == "completed"
    assert event(db, med(db, kamla, "Metformin")).status == "taken"
    am = event(db, med(db, kamla, "Amlodipine"))
    assert am.status == "missed" and am.reason == "side_effect"
    assert event(db, med(db, kamla, "Thyroxine")).status == "taken"
    assert db.query(Symptom).filter_by(call_id=call.id, kind="side_effect").count() == 1
    assert med(db, kamla, "Amlodipine").stock == 10
    assert db.query(Alert).filter_by(call_id=call.id, type="low_stock").count() == 1


def test_baad_mein(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["baad mein"])
    assert turns[-1].ended and call.outcome == "later"
    assert db.query(Call).filter_by(patient_id=kamla.id, status="scheduled").count() == 1


def test_red_flag_ends_call(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "seene mein dard hai"])
    assert turns[-1].ended
    assert turns[-1].line == "Yeh zaroori hai. Main abhi aapke bete ko bata rahi hoon. Takleef badhe toh 108 par call karein."
    assert db.query(Alert).filter_by(call_id=call.id, priority="red").count() == 1
    assert call.outcome == "red_flag"


def test_sugar_reading_red_flag(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "haan le li, aaj sugar 320 aaya"])
    assert turns[-1].ended and call.outcome == "red_flag"


def test_low_confidence_reask_then_unclear(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "hmm", "hmm"])
    assert turns[2].line == "Sirf haan ya na boliye, Metformin li?"
    assert event(db, med(db, kamla, "Metformin")).status == "unclear"
    assert db.query(Alert).filter_by(call_id=call.id, type="unclear").count() == 1
    assert "Amlodipine" in turns[3].line


def test_empty_transcript_is_low_confidence(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "   "])
    assert turns[-1].line == "Sirf haan ya na boliye, Metformin li?"
    assert not turns[-1].ended


def test_silence_twice_schedules_retry(db, kamla):
    call = new_call(db, kamla)
    eng = CallEngine(db, call)
    eng.start()
    t1 = eng.handle(None, event="silence")
    assert "Aap sun rahe hain?" in t1.line and not t1.ended
    t2 = eng.handle(None, event="silence")
    assert t2.ended
    assert db.query(Call).filter_by(patient_id=kamla.id, status="scheduled").count() == 1


def test_noisy(db, kamla):
    call = new_call(db, kamla)
    eng = CallEngine(db, call)
    eng.start()
    assert eng.handle(None, event="noisy").line.startswith("Thoda phone ke paas aaiye.")


def test_correction_overwrites(db, kamla):
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "haan le li", "nahi nahi, metformin nahi li"])
    assert event(db, med(db, kamla, "Metformin")).status == "missed"
    assert "Metformin nahi li" in turns[-1].line
    assert "Amlodipine" in turns[-1].line


def test_no_due_meds_skips_to_wellbeing(db, kamla):
    m = med(db, kamla, "Metformin")
    m.active = False
    db.commit()
    call = new_call(db, kamla, slot="evening")
    turns = run(db, call, ["haan bolo"])
    assert turns[-1].step == "wellbeing_sleep"


def test_inbound_concern_recorded(db, kamla):
    call = new_call(db, kamla, slot=None, direction="inbound")
    turns = run(db, call, ["ghutne mein dard hai", "nahi"])
    assert turns[-1].ended
    assert db.query(Symptom).filter_by(call_id=call.id, kind="concern").count() == 1


def test_pending_schedules_recheck(db, kamla):
    call = new_call(db, kamla)
    run(db, call, ["haan bolo", "abhi leta hoon"])
    assert event(db, med(db, kamla, "Metformin")).status == "pending"
    assert db.query(Call).filter_by(patient_id=kamla.id, status="scheduled").count() == 1


def test_warmup_lines_match_engine_output(db, kamla):
    """Warm-up must produce exactly the strings the engine speaks, or the cache never hits."""
    from app.services.warmup import lines_for
    call = new_call(db, kamla)
    turns = run(db, call, ["haan bolo", "haan le li", "nahi li"])
    warm = set(lines_for(kamla))
    assert turns[0].line in warm and turns[1].line in warm and turns[3].line in warm
