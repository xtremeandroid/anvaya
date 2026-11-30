"""STT chain (Wispr -> Gemini) and TTS (Gemini, disk-cached). Browser handles the last fallback."""
import base64
import hashlib
import logging
import os

from app.config import settings
from app.providers import ProviderError, gemini, wispr

log = logging.getLogger("anvaya.speech")


def stt_providers() -> list[str]:
    return [n for n, mod in (("wispr", wispr), ("gemini", gemini)) if mod.available()]


def stt(wav: bytes, language: str, hints: list[str], conversation=None, call_id=None) -> tuple[str, str]:
    if wispr.available():
        try:
            return wispr.transcribe(wav, language, hints, conversation, call_id), "wispr"
        except ProviderError as e:
            log.warning("wispr STT failed, falling back: %s", e)
    if gemini.available():
        try:
            return gemini.transcribe(wav, language, hints), "gemini"
        except ProviderError as e:
            log.warning("gemini STT failed: %s", e)
    raise ProviderError("no_server_stt")


def tts(text: str, language: str) -> tuple[str | None, str | None]:
    if not gemini.tts_available() or not text:
        return None, None
    key = hashlib.sha1(f"{language}|{text}".encode()).hexdigest()
    path = os.path.join(settings.audio_dir, "tts", f"{key}.wav")
    try:
        if os.path.exists(path):
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode(), "gemini"
        wav = gemini.tts(text, language)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(wav)
        return base64.b64encode(wav).decode(), "gemini"
    except (ProviderError, OSError) as e:
        log.warning("TTS failed, browser will speak: %s", e)
        return None, None
