"""Instant understanding for exact one-word / stock answers (most of a call); everything else goes to the LLM."""
import pytest

from app.engine import nlu
from app.engine.quick import quick
from app.providers import llm
from app.schemas import MedInfo, NLUContext

MEDS = [MedInfo(id=1, brand="Metformin", generic="metformin", purpose="sugar", look="safed gol goli")]


def ctx(expect, lang="hi"):
    return NLUContext(language=lang, expect=expect, medicines=MEDS, current_medicine_id=1)


@pytest.mark.parametrize("text,expect,intent,status", [
    ("Haan.", "dose", "taken", "taken"), ("haan ji", "dose", "taken", "taken"), ("Le li.", "dose", "taken", "taken"),
    ("Haan le li", "dose", "taken", "taken"), ("Nahi.", "dose", "not_taken", "missed"), ("nahi li", "dose", "not_taken", "missed"),
    ("Haan bolo", "yes_no", "yes", None), ("Ji haan.", "confirm", "yes", None), ("Nahi", "confirm", "no", None),
    ("ஆமா", "dose", "taken", "taken"), ("Ho", "yes_no", "yes", None), ("Yes.", "yes_no", "yes", None),
])
def test_exact_short_answers_are_instant(text, expect, intent, status):
    r = quick(text, ctx(expect, "ta" if text == "ஆமா" else "mr" if text == "Ho" else "en" if text == "Yes." else "hi"))
    assert r is not None and r.intent == intent and r.status == status and r.confidence >= 0.9


@pytest.mark.parametrize("text", ["Theek hai.", "Badhiya", "Achhi thi"])
def test_fine_wellbeing_is_instant(text):
    r = quick(text, ctx("wellbeing"))
    assert r.intent == "wellbeing" and r.wellbeing_ok is True


@pytest.mark.parametrize("text,expect", [
    ("haan par ghutne mein dard hai", "dose"), ("nahi li, bhool gayi", "dose"), ("hmm", "dose"),
    ("nahi", "wellbeing"), ("haan", "reason"), ("das", "number"), ("seene mein dard", "dose"), ("", "dose"),
])
def test_anything_else_goes_to_the_llm(text, expect):
    assert quick(text, ctx(expect)) is None


@pytest.mark.real_nlu
def test_classify_skips_llm_for_exact_short_answers(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "usable", lambda: ["openai"])
    monkeypatch.setattr(llm, "module", lambda n: type("M", (), {"generate_json": staticmethod(lambda *a, **k: calls.append(1) or {"intent": "unclear", "confidence": 0.2})}))
    assert nlu.classify("Haan le li.", ctx("dose")).status == "taken" and calls == []
    nlu.classify("haan le li thi subah", ctx("dose"))
    assert calls   # anything that isn't an exact short answer goes to the LLM
