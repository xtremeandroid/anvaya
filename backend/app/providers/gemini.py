"""Google Gemini: answer understanding (strict JSON), translation, TTS, fallback STT."""
import io
import json
import time
import logging
import wave

from pydantic import BaseModel

from app.config import settings
from app.providers import ProviderError

log = logging.getLogger("anvaya.gemini")
_client = None

LANG_NAMES = {"hi": "Hindi", "ta": "Tamil", "mr": "Marathi", "en": "English"}


def available() -> bool:
    return bool(settings.gemini_api_key)


def tts_available() -> bool:
    return available() and bool(settings.gemini_tts_model)


FALLBACK_BUDGET_S = 3.0
RETRYABLE = ("503", "429", "404", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "NOT_FOUND", "high demand")


def _models() -> list[str]:
    return list(dict.fromkeys([settings.gemini_model, *settings.gemini_fallback_models]))


def _generate(contents, config_kwargs: dict, timeout: float):
    """generate_content on the primary model, falling back to lighter models when overloaded/retired."""
    client, types, http = _get_client(timeout)
    last = None
    started = time.monotonic()
    for model in _models():
        if last is not None and time.monotonic() - started > FALLBACK_BUDGET_S:
            break  # a live call can't wait for a chain of overloaded models; keywords take over
        try:
            return client.models.generate_content(
                model=model, contents=contents,
                config=types.GenerateContentConfig(http_options=http, **config_kwargs))
        except Exception as e:  # noqa: BLE001
            last = e
            if not any(k in str(e) for k in RETRYABLE):
                break
            log.warning("gemini model %s unavailable, trying next: %s", model, str(e)[:120])
    raise last


def _get_client(timeout: float):
    global _client
    from google import genai
    from google.genai import types
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client, types, types.HttpOptions(timeout=int(timeout * 1000))


def generate_json(prompt: str, schema: type[BaseModel], timeout: float = 10.0) -> dict:
    if not available():
        raise ProviderError("gemini unavailable")
    try:
        resp = _generate(prompt, dict(response_mime_type="application/json",
                                      response_json_schema=_clean_schema(schema), temperature=0), timeout)
        return json.loads(resp.text)
    except Exception as e:  # noqa: BLE001 — any failure falls back
        log.warning("gemini generate_json failed: %s", e)
        raise ProviderError(str(e)) from e


def generate_text(prompt: str, timeout: float = 10.0) -> str:
    if not available():
        raise ProviderError("gemini unavailable")
    try:
        resp = _generate(prompt, dict(temperature=0), timeout)
        return (resp.text or "").strip()
    except Exception as e:  # noqa: BLE001
        log.warning("gemini generate_text failed: %s", e)
        raise ProviderError(str(e)) from e


def transcribe(wav: bytes, language: str, hints: list[str], **_) -> str:
    if not available():
        raise ProviderError("gemini unavailable")
    try:
        client, types, http = _get_client(15.0)
        prompt = (f"Transcribe this phone audio of an elderly Indian patient speaking mostly "
                  f"{LANG_NAMES.get(language, 'Hindi')} (may mix English). Output only the verbatim transcript, "
                  f"Hindi/Marathi in romanized Latin script, Tamil in Tamil script. If there is no speech output nothing. "
                  f"Words likely to appear: {', '.join(hints[:40])}.")
        resp = _generate([prompt, types.Part.from_bytes(data=wav, mime_type="audio/wav")], dict(temperature=0), 15.0)
        return (resp.text or "").strip()
    except Exception as e:  # noqa: BLE001
        log.warning("gemini transcribe failed: %s", e)
        raise ProviderError(str(e)) from e


def tts(text: str, language: str) -> bytes:
    """Returns WAV bytes."""
    if not tts_available():
        raise ProviderError("gemini tts unavailable")
    try:
        client, types, http = _get_client(20.0)
        prompt = (f"Speak this in {LANG_NAMES.get(language, 'Hindi')} in a warm, gentle, clear voice, slightly slow, "
                  f"for an elderly listener on the phone:\n{text}")
        resp = client.models.generate_content(
            model=settings.gemini_tts_model, contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"], http_options=http,
                speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore"))),
            ),
        )
        part = resp.candidates[0].content.parts[0].inline_data
        pcm, mime = part.data, part.mime_type or ""
        rate = 24000
        if "rate=" in mime:
            rate = int(mime.split("rate=")[1].split(";")[0])
        return pcm_to_wav(pcm, rate)
    except Exception as e:  # noqa: BLE001
        log.warning("gemini tts failed: %s", e)
        raise ProviderError(str(e)) from e


def pcm_to_wav(pcm: bytes, rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _clean_schema(schema: type[BaseModel]) -> dict:
    return schema.model_json_schema()
