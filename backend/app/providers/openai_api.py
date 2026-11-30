"""OpenAI provider: speech-to-text, text-to-speech and JSON/text generation over plain HTTPS."""
import json
import logging

import httpx

from app.config import settings
from app.providers import ProviderError

log = logging.getLogger("anvaya.openai")
BASE = "https://api.openai.com/v1"
LANG_NAMES = {"hi": "Hindi", "mr": "Marathi", "ta": "Tamil", "en": "English"}


def available() -> bool:
    return bool(settings.openai_api_key)


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.openai_api_key}"}


def _check(r: httpx.Response, what: str) -> httpx.Response:
    if r.status_code != 200:
        raise ProviderError(f"openai {what} {r.status_code}: {r.text[:200]}")
    return r


def stt_prompt(language: str, question: str | None, hints: list[str]) -> str:
    """Context makes short answers transcribable ("Bhugat chahiye" -> "Bhookh achhi hai")."""
    script = "Tamil script" if language == "ta" else "plain English" if language == "en" else \
        "Roman letters (Hinglish, e.g. 'Haan, le li'), not Devanagari"
    p = f"Phone call with an elderly Indian patient speaking {LANG_NAMES.get(language, 'Hindi')}. Write it in {script}."
    if question:
        p += f" Anvaya just asked: {question}"
    if hints:
        p += f" Words that may appear: {', '.join(hints[:30])}."
    return p


def transcribe(wav: bytes, language: str, hints: list[str] | None = None, question: str | None = None, **_) -> str:
    if not available():
        raise ProviderError("openai unavailable")
    try:
        r = httpx.post(f"{BASE}/audio/transcriptions", headers=_headers(), timeout=settings.openai_stt_timeout,
                       data={"model": settings.openai_stt_model, "language": language,
                             "prompt": stt_prompt(language, question, hints or [])},
                       files={"file": ("turn.wav", wav, "audio/wav")})
        return (_check(r, "stt").json().get("text") or "").strip()
    except httpx.HTTPError as e:
        raise ProviderError(f"openai stt: {e}") from e


def tts(text: str, language: str) -> bytes:
    if not available():
        raise ProviderError("openai unavailable")
    try:
        r = httpx.post(f"{BASE}/audio/speech", headers=_headers(), timeout=30, json={
            "model": settings.openai_tts_model, "voice": settings.openai_tts_voice, "input": text,
            "response_format": "wav",
            "instructions": f"Speak {LANG_NAMES.get(language, 'Hindi')} with a natural Indian accent, warm, gentle "
                            f"and slightly slow, for an elderly listener on the phone."})
        return _check(r, "tts").content
    except httpx.HTTPError as e:
        raise ProviderError(f"openai tts: {e}") from e


def _chat(prompt: str, timeout: float, response_format: dict | None = None) -> str:
    if not available():
        raise ProviderError("openai unavailable")
    body = {"model": settings.openai_model, "messages": [{"role": "user", "content": prompt}]}
    if settings.openai_model.startswith("gpt-5"):
        body["reasoning_effort"] = "none"  # classification, not reasoning: fastest and cheapest
    if response_format:
        body["response_format"] = response_format
    try:
        r = _check(httpx.post(f"{BASE}/chat/completions", headers=_headers(), json=body, timeout=timeout), "chat")
        return r.json()["choices"][0]["message"]["content"] or ""
    except (httpx.HTTPError, KeyError, IndexError) as e:
        raise ProviderError(f"openai chat: {e}") from e


def generate_json(prompt: str, schema, timeout: float = 10.0) -> dict:
    from app.providers.gemini import _clean_schema
    fmt = {"type": "json_schema", "json_schema": {"name": "result", "schema": _clean_schema(schema), "strict": False}}
    try:
        return json.loads(_chat(prompt, timeout, fmt))
    except json.JSONDecodeError as e:
        raise ProviderError(f"openai bad json: {e}") from e


def generate_text(prompt: str, timeout: float = 10.0) -> str:
    return _chat(prompt, timeout).strip()
