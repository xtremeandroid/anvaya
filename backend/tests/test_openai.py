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


def test_stt_openai_first_with_question_context(monkeypatch):
    monkeypatch.setattr(settings, "stt_providers", "openai,sarvam")
    seen = {}
    def tr(wav, lang, hints, question=None):
        seen["q"] = question
        return "Bhookh achhi hai."
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(openai_api, "transcribe", tr)
    monkeypatch.setattr(sarvam, "available", lambda: True)
    convo = [{"speaker": "anvaya", "text": "Neend kaisi aayi?"}, {"speaker": "patient", "text": "theek"},
             {"speaker": "anvaya", "text": "Bhookh theek hai?"}]
    assert speech.stt(b"wav", "hi", [], convo) == ("Bhookh achhi hai.", "openai")
    assert seen["q"] == "Bhookh theek hai?"


def test_stt_falls_back_to_sarvam(monkeypatch):
    monkeypatch.setattr(settings, "stt_providers", "openai,sarvam")
    def boom(*a, **k):
        raise ProviderError("openai down")
    monkeypatch.setattr(openai_api, "available", lambda: True)
    monkeypatch.setattr(openai_api, "transcribe", boom)
    monkeypatch.setattr(sarvam, "available", lambda: True)
    monkeypatch.setattr(sarvam, "transcribe", lambda *a, **k: "haan")
    assert speech.stt(b"wav", "hi", [], []) == ("haan", "sarvam")


def test_stt_prompt_script_per_language():
    hi = openai_api.stt_prompt("hi", "Bhookh theek hai?", ["Metformin"])
    assert "Roman" in hi and "Bhookh theek hai?" in hi and "Metformin" in hi
    assert "Tamil script" in openai_api.stt_prompt("ta", None, [])


def test_defaults_keep_previous_providers_first(monkeypatch):
    for m in (openai_api, sarvam, gemini):
        monkeypatch.setattr(m, "available", lambda: True)
    assert speech.stt_providers() == ["sarvam", "gemini", "openai"]
    assert speech.tts_provider() == "sarvam" and llm.name() == "gemini"


def test_openai_only(monkeypatch):
    """`STT_PROVIDERS=openai` etc. in .env: nothing else is used even if its key is set."""
    for m in (openai_api, sarvam, gemini):
        monkeypatch.setattr(m, "available", lambda: True)
    monkeypatch.setattr(settings, "stt_providers", "openai")
    monkeypatch.setattr(settings, "tts_providers", "openai")
    monkeypatch.setattr(settings, "llm_providers", "openai")
    assert speech.stt_providers() == ["openai"] and speech.tts_provider() == "openai" and llm.name() == "openai"
