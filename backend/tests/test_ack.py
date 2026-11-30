"""Anvaya's AI-written acknowledgement: echoes what the patient said, never advises. Unsafe -> fixed template."""
import pytest

from app.engine import nlu
from app.engine.ack import safe_ack
from app.engine.call_engine import CallEngine
from app.models import Call, Patient
from app.providers import llm
from app.schemas import MedInfo, NLUContext, NLUResult
from app.seed import seed

MEDS = ["Metformin", "Amlodipine", "Thyroxine"]


@pytest.mark.parametrize("text", [
    "Achha, aaj bhookh kam lagi. Main aapke bete ko bata dungi.",
    "Bure sapne pareshan karte hain, samajh sakti hoon.",
    "Chakkar aana sach mein takleef wali baat hai.",
])
def test_accepts_warm_reflective_hindi(text):
    assert safe_ack(text, "hi", MEDS) == text


@pytest.mark.parametrize("text,why", [
    ("Kya aapne khana khaya?", "asks a question"),
    ("Metformin se chakkar aa sakta hai.", "names a medicine"),
    ("Dawai thodi der baad lijiye.", "medicine + advice"),
    ("Aaram kijiye, sab theek ho jayega.", "advice / promise"),
    ("Doctor se zaroor milna.", "sends to doctor"),
    ("Aapki sugar badh gayi hogi.", "diagnosis"),
    ("2 din se aisa hai, samajh gayi.", "number"),
    ("अच्छा, समझ गई।", "wrong script for hi (Devanagari)"),
    ("Achha " * 20, "too long"),
    ("", "empty"),
])
def test_rejects_unsafe(text, why):
    assert safe_ack(text, "hi", MEDS) is None, why


def test_tamil_must_be_tamil_script():
    assert safe_ack("சரி, தூக்கம் சரியா வரலை, புரியுது.", "ta", MEDS)
    assert safe_ack("Sari, thookam varala.", "ta", MEDS) is None


@pytest.fixture
def kamla(db):
    seed(db)
    return db.query(Patient).filter_by(name="Kamla Sharma").one()


def _at_appetite(db, kamla):
    c = Call(patient_id=kamla.id, direction="outbound", slot="evening", status="ringing", attempt=1, state={}, transcript=[])
    db.add(c); db.commit()
    e = CallEngine(db, c); e.start()
    for a in ["haan bolo", "haan le li", "theek"]:
        e.handle(a)
    return e


def test_engine_speaks_safe_ack_then_scripted_question(db, kamla, monkeypatch):
    e = _at_appetite(db, kamla)
    monkeypatch.setattr(nlu, "classify", lambda text, ctx: NLUResult(
        intent="wellbeing", wellbeing_ok=False, confidence=0.9, translation_en="No appetite today.",
        ack="Achha, aaj bhookh kam lagi.", ack_en="I see, less appetite today."))
    t = e.handle("bhookh nahi lagi aaj")
    assert t.line == "Achha, aaj bhookh kam lagi. Thoda batayiye, kya pareshani hai?"
    assert "likh liya" not in t.line


def test_engine_falls_back_when_ack_unsafe(db, kamla, monkeypatch):
    e = _at_appetite(db, kamla)
    monkeypatch.setattr(nlu, "classify", lambda text, ctx: NLUResult(
        intent="wellbeing", wellbeing_ok=False, confidence=0.9, ack="Khana kha ke dawai lijiye."))
    t = e.handle("bhookh nahi lagi")
    e2 = e.handle("bahut kam khaya")      # followup: no ack at all -> fixed template
    assert "dawai" not in t.line
    assert e2.line.startswith("Theek hai, likh liya.")


def test_problem_answers_go_to_ai_for_ack_but_fine_stays_instant(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "generate_json", lambda *a, **k: calls.append(1) or {"intent": "wellbeing", "wellbeing_ok": False, "confidence": 0.9})
    ctx = NLUContext(language="hi", expect="wellbeing", medicines=[MedInfo(id=1, brand="Metformin", generic="m", purpose="sugar", look="x")])
    nlu.classify("theek", ctx)
    assert calls == []
    nlu.classify("bhookh nahi lagi aaj", ctx)
    nlu.classify("chakkar aata hai isse", ctx.model_copy(update={"expect": "reason"}))
    assert len(calls) == 2


def test_prompt_asks_for_ack_only_on_free_text_steps():
    ctx = NLUContext(language="hi", expect="reason", question="Kyun reh gayi?")
    assert "ack" in nlu._prompt("chakkar", ctx)
    assert "ack:" not in nlu._prompt("haan", ctx.model_copy(update={"expect": "dose"}))


def test_patient_reasons_in_their_own_words_are_fine():
    assert safe_ack("Achha, chakkar aate the isliye chhod diya, samajh sakti hoon.", "hi", MEDS)


@pytest.mark.parametrize("text", ["Achha beta, akela lag raha hai.", "Chhod dijiye, theek hai.", "Isko chhod do."])
def test_rejects_disrespect_and_stop_advice(text):
    assert safe_ack(text, "hi", MEDS) is None


def test_prompt_asks_for_warmth_and_respect():
    p = nlu._prompt("akela lagta hai", NLUContext(language="hi", expect="concern"))
    assert "samajh sakti hoon" in p and "beta" in p
