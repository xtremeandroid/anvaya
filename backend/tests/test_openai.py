"""Providers are picked from .env (LLM_PROVIDERS / STT_PROVIDERS / TTS_PROVIDERS), tried in order."""
from app.config import settings
from app.providers import ProviderError, gemini, llm, openai_api, sarvam, speech
from app.schemas import NLUResult


def test_llm_order_from_settings(monkeypatch):
    monkeypatch.setattr(settings, "llm_providers", "openai,gemini")
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(openai_api, "generate_json", lambda p, s, **k: {"intent": "yes", "confidence": 0.9})
    monkeypatch.setattr(gemini, "available", lambda: True)
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: (_ for _ in ()).throw(AssertionError("gemini called")))
    assert llm.generate_json("p", NLUResult)["intent"] == "yes"
    assert llm.name() == "openai"


def test_llm_falls_back_to_gemini(monkeypatch):
    monkeypatch.setattr(settings, "llm_providers", "openai,gemini")
    def boom(*a, **k):
        raise ProviderError("openai 429")
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(openai_api, "generate_json", boom)
    monkeypatch.setattr(gemini, "available", lambda: True)
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"intent": "no", "confidence": 0.9})
    assert llm.generate_json("p", NLUResult)["intent"] == "no"


def test_llm_unavailable_without_keys():
    assert not llm.available() and llm.name() == "keywords"


def test_stt_never_sends_the_question_or_example_answers(monkeypatch):
    """Primed with "Anvaya asked: ...le li?" or an example like 'Haan, le li', gpt-4o-transcribe returned
    "Haan, le li." for pure silence/noise 6/6 times — a dose recorded that nobody confirmed."""
    p = openai_api.stt_prompt("hi")
    assert "le li" not in p.lower() and "asked" not in p.lower() and "haan" not in p.lower()
    assert "Tamil script" in openai_api.stt_prompt("ta")


def test_stt_falls_back_to_sarvam(monkeypatch):
    monkeypatch.setattr(settings, "stt_providers", "openai,sarvam")
    def boom(*a, **k):
        raise ProviderError("openai down")
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(openai_api, "transcribe", boom)
    monkeypatch.setattr(sarvam, "available", lambda: True)
    monkeypatch.setattr(sarvam, "transcribe", lambda *a, **k: "haan")
    assert speech.stt(b"wav", "hi", [], []) == ("haan", "sarvam")




def test_defaults_are_best_per_task():
    from app.config import Settings
    f = Settings.model_fields
    assert f["stt_providers"].default == "sarvam,openai,gemini"   # Sarvam: returns nothing on noise (no invented answers)
    assert f["tts_providers"].default == "sarvam,openai,gemini"   # natural Indian voices first
    assert f["llm_providers"].default == "openai,gemini"


def test_slow_openai_stt_falls_back_to_sarvam(monkeypatch):
    import httpx
    monkeypatch.setattr(settings, "stt_providers", "openai,sarvam")
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(sarvam, "available", lambda: True)
    monkeypatch.setattr(sarvam, "transcribe", lambda *a, **k: "haan")
    def slow(*a, **k):
        raise httpx.ReadTimeout("took too long")
    monkeypatch.setattr(httpx, "post", slow)
    assert speech.stt(b"wav", "hi", [], []) == ("haan", "sarvam")


def test_openai_only(monkeypatch):
    """`STT_PROVIDERS=openai` etc. in .env: nothing else is used even if its key is set."""
    for m in (openai_api, sarvam, gemini):
        monkeypatch.setattr(m, "available", lambda: True)
    monkeypatch.setattr(settings, "stt_providers", "openai")
    monkeypatch.setattr(settings, "tts_providers", "openai")
    monkeypatch.setattr(settings, "llm_providers", "openai")
    assert speech.stt_providers() == ["openai"] and speech.tts_provider() == "openai" and llm.name() == "openai"
