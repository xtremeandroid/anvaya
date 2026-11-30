from app.engine import nlu
from app.providers import gemini
from app.schemas import MedInfo, NLUContext

MEDS = [MedInfo(id=1, brand="Metformin", generic="metformin", purpose="sugar", look="safed gol goli")]
CTX = NLUContext(language="hi", expect="dose", medicines=MEDS, current_medicine_id=1, question="Metformin le li?")


def _on(monkeypatch, fn):
    monkeypatch.setattr(gemini, "available", lambda: True)
    monkeypatch.setattr(gemini, "generate_json", fn)


def test_fallback_on_provider_error(monkeypatch):
    def boom(*a, **k):
        raise gemini.ProviderError("429")
    _on(monkeypatch, boom)
    r = nlu.classify("haan le li", CTX)
    assert r.status == "taken" and r.confidence >= 0.6


def test_fallback_on_schema_error(monkeypatch):
    _on(monkeypatch, lambda *a, **k: {"intent": "banana"})
    assert nlu.classify("haan le li", CTX).status == "taken"


def test_red_flag_union(monkeypatch):
    _on(monkeypatch, lambda *a, **k: {"intent": "concern", "symptoms": [], "confidence": 0.9})
    assert "breathlessness" in nlu.classify("saans phool rahi hai", CTX).symptoms


def test_unknown_medicine_id_dropped(monkeypatch):
    _on(monkeypatch, lambda *a, **k: {"intent": "taken", "status": "taken", "medicine_id": 999, "confidence": 0.9})
    assert nlu.classify("haan beta woh wali goli subah hi le li thi maine", CTX).medicine_id is None


def test_uses_llm_when_valid(monkeypatch):
    _on(monkeypatch, lambda *a, **k: {"intent": "reason", "reason": "side_effect", "symptoms": ["dizziness"],
                                      "confidence": 0.92, "translation_en": "It makes me dizzy"})
    r = nlu.classify("woh kya hai na beta", CTX.model_copy(update={"expect": "reason"}))
    assert r.reason == "side_effect" and r.translation_en == "It makes me dizzy"


# --- latency: confident short answers skip Gemini -------------------------------------------
def _spy(monkeypatch):
    calls = []
    _on(monkeypatch, lambda *a, **k: calls.append(1) or {"intent": "unclear", "confidence": 0.9})
    return calls


def test_fast_path_skips_gemini_for_clear_dose_answer(monkeypatch):
    calls = _spy(monkeypatch)
    r = nlu.classify("haan le li", CTX)
    assert r.status == "taken" and calls == []


def test_fast_path_skips_gemini_for_yes_and_numbers(monkeypatch):
    calls = _spy(monkeypatch)
    assert nlu.classify("haan bolo", CTX.model_copy(update={"expect": "yes_no"})).intent == "yes"
    assert nlu.classify("das", CTX.model_copy(update={"expect": "number"})).value == 10
    assert nlu.classify("theek", CTX.model_copy(update={"expect": "wellbeing"})).wellbeing_ok is True
    assert calls == []


def _old_symptom_answers_used_gemini(monkeypatch):
    calls = _spy(monkeypatch)
    nlu.classify("chakkar aata hai isse", CTX.model_copy(update={"expect": "reason"}))
    nlu.classify("neend nahi aayi", CTX.model_copy(update={"expect": "wellbeing"}))
    assert len(calls) == 2


def test_long_or_unclear_dose_answers_use_gemini(monkeypatch):
    calls = _spy(monkeypatch)
    nlu.classify("hmm", CTX)
    nlu.classify("subah wali li thi par shaam ko shayad bhool gayi thi beta", CTX)
    assert len(calls) == 2


def test_pata_nahi_is_not_missed():
    from app.engine.keywords import dose_status
    assert dose_status("pata nahi") is None
    assert dose_status("yaad nahi") is None


def test_symptom_answers_skip_gemini_when_keywords_are_sure(monkeypatch):
    """Reason/since/wellbeing/concern answers no longer wait on Gemini; translation is filled in later."""
    calls = _spy(monkeypatch)
    r = nlu.classify("chakkar aata hai isse", CTX.model_copy(update={"expect": "reason"}))
    assert r.reason == "side_effect" and "dizziness" in r.symptoms
    nlu.classify("do din se", CTX.model_copy(update={"expect": "since"}))
    nlu.classify("neend nahi aayi", CTX.model_copy(update={"expect": "wellbeing"}))
    assert calls == []


def test_vague_reason_still_uses_gemini(monkeypatch):
    calls = _spy(monkeypatch)
    nlu.classify("woh kya hai na beta", CTX.model_copy(update={"expect": "reason"}))
    assert len(calls) == 1
