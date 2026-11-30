"""Wispr Flow speech-to-text (primary STT). Docs: https://api-docs.wisprflow.ai/"""
import base64
import logging

import httpx

from app.config import settings
from app.providers import ProviderError

log = logging.getLogger("anvaya.wispr")
URL = "https://platform-api.wisprflow.ai/api/v1/dash/api"


def available() -> bool:
    return bool(settings.wispr_api_key)


def transcribe(wav: bytes, language: str, hints: list[str], conversation: list[dict] | None = None,
               call_id: int | None = None) -> str:
    """wav: 16 kHz mono 16-bit PCM WAV. Returns transcript text."""
    if not available():
        raise ProviderError("wispr unavailable")
    b64 = base64.b64encode(wav).decode()
    headers = {"Authorization": f"Bearer {settings.wispr_api_key}"}
    context = {"app": {"name": "Anvaya", "type": "other"}, "dictionary_context": hints[:100]}
    if conversation:
        context["conversation"] = {"id": str(call_id or ""), "participants": ["Anvaya", "Patient"],
                                   "messages": [{"role": "assistant" if m["speaker"] == "anvaya" else "user",
                                                 "content": m["text"]} for m in conversation[-6:] if m.get("text")]}
    bodies = [
        {"audio": b64, "language": [language], "context": context},
        {"audio": b64, "properties": {"language": language}},  # OpenAPI-documented legacy shape
    ]
    last = None
    for body in bodies:
        try:
            r = httpx.post(URL, json=body, headers=headers, timeout=10)
            if r.status_code == 200:
                return (r.json().get("text") or "").strip()
            last = f"{r.status_code} {r.text[:200]}"
            if r.status_code in (401, 403, 413):
                break
        except httpx.HTTPError as e:
            last = str(e)
            break
    log.warning("wispr failed: %s", last)
    raise ProviderError(f"wispr: {last}")
