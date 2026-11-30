from datetime import datetime, timedelta, timezone

import pytest

from app import clock
from app.engine import keywords as kw
from app.engine import nlu
from app.engine.call_engine import CallEngine
from app.models import Call, Patient
from app.providers import gemini
from app.schemas import MedInfo, NLUContext
from app.seed import seed

LIMITS = {"sugar_max": 250, "sugar_min": 70, "bp_sys_max": 160, "bp_sys_min": 90}


# C1: medicine mentions must not be red flags
@pytest.mark.parametrize("text", ["haan sugar ki ek goli le li", "BP ki dawai do baar leti hoon",
                                  "blood pressure ki goli le li", "sugar wali le li"])
def test_medicine_mentions_are_not_red_flags(text):
    assert kw.detect_red_flags(text) == []
    assert kw.reading_out_of_limits(text, None, LIMITS) is None


def test_real_readings_still_flag():
    assert kw.reading_out_of_limits("sugar 320 aaya", None, LIMITS) == "sugar_high"
    assert kw.reading_out_of_limits("aaj sugar 40 thi", None, LIMITS) == "sugar_low"
    assert kw.reading_out_of_limits("bp 190 hai", None, LIMITS) == "bp_high"
    assert kw.detect_red_flags("khansi mein khoon aaya") == ["blood_in_cough"]
    assert kw.detect_red_flags("chest pain ho raha hai") == ["chest_pain"]


def test_engine_sugar_wali_not_red_flag(db):
    seed(db)
    p = db.query(Patient).filter_by(name="Kamla Sharma").one()
    c = Call(patient_id=p.id, direction="outbound", slot="morning", status="ringing", attempt=1, state={}, transcript=[])
    db.add(c); db.commit()
    e = CallEngine(db, c); e.start(); e.handle("haan bolo")
    t = e.handle("haan sugar wali ek goli le li")
    assert not t.ended and c.outcome != "red_flag"


# I1: state must persist across requests (fresh engine + reloaded call each turn)
def test_correction_persists_across_requests(db):
    seed(db)
    p = db.query(Patient).filter_by(name="Kamla Sharma").one()
    c = Call(patient_id=p.id, direction="outbound", slot="morning", status="ringing", attempt=1, state={}, transcript=[])
    db.add(c); db.commit()
    cid = c.id
    CallEngine(db, c).start()
    last = None
    for a in ["haan bolo", "haan le li", "nahi nahi, metformin nahi li", "haan le li", "bhool gayi",
              "haan le li", "theek", "theek", "das", "haan"]:
        db.expire_all()
        call = db.get(Call, cid)
        last = CallEngine(db, call).handle(a)
    assert "Metformin nahi li" in last.line, last.line


# I2: missing confidence from the LLM must not force everything to "unclear"
def test_missing_confidence_uses_keyword_confidence(monkeypatch):
    monkeypatch.setattr(gemini, "available", lambda: True)
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"intent": "taken", "status": "taken"})
    ctx = NLUContext(language="hi", expect="dose", medicines=[MedInfo(id=1, brand="Metformin")], current_medicine_id=1)
    assert nlu.classify("haan le li", ctx).confidence >= 0.6


# TZ: clock is India time regardless of container TZ
def test_clock_is_ist():
    ist = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).replace(tzinfo=None)
    assert abs((clock.now() - ist).total_seconds()) < 60


# Live finding: keyword fallback missed "sir ghoomta" as a side effect
@pytest.mark.parametrize("text", ["isse sir ghoomta hai", "ghabrahat hoti hai", "isse pet kharab ho jata hai"])
def test_any_known_symptom_means_side_effect(text):
    ctx = NLUContext(language="hi", expect="reason", medicines=[], current_medicine_id=None)
    assert kw.classify_keywords(text, ctx).reason == "side_effect"


# Live finding: a timed-out model must not trigger a cascade of slow retries
def test_deadline_not_retried(monkeypatch):
    calls = []

    class Models:
        def generate_content(self, model, contents, config):
            calls.append(model)
            raise Exception("504 DEADLINE_EXCEEDED")

    class Client:
        models = Models()

    from google.genai import types
    monkeypatch.setattr(gemini, "_get_client", lambda t: (Client(), types, types.HttpOptions(timeout=10000)))
    with pytest.raises(Exception):
        gemini._generate("x", {}, 10)
    assert len(calls) == 1
