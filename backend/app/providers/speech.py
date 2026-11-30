"""STT chain (Sarvam -> Gemini) and TTS chain (Sarvam -> Gemini, disk-cached). The browser is the last fallback."""
import base64
import hashlib
import logging
import os

from app.config import settings
from app.providers import ProviderError, gemini, sarvam

log = logging.getLogger("anvaya.speech")


def stt_providers() -> list[str]:
    return [n for n, ok in (("sarvam", sarvam.available()), ("gemini", gemini.available())) if ok]


def tts_provider() -> str:
    return "sarvam" if sarvam.available() else "gemini" if gemini.tts_available() else "browser"


def stt(wav: bytes, language: str, hints: list[str], conversation=None, call_id=None) -> tuple[str, str]:
    if sarvam.available():
        try:
            return sarvam.transcribe(wav, language, hints), "sarvam"
        except ProviderError as e:
            log.warning("sarvam STT failed, falling back: %s", e)
    if gemini.available():
        try:
            return gemini.transcribe(wav, language, hints), "gemini"
        except ProviderError as e:
            log.warning("gemini STT failed: %s", e)
    raise ProviderError("no_server_stt")


def tts(text: str, language: str) -> tuple[str | None, str | None]:
    if not text:
        return None, None
    for name, mod, ok in (("sarvam", sarvam, sarvam.available()), ("gemini", gemini, gemini.tts_available())):
        if not ok:
            continue
        key = hashlib.sha1(f"{name}|{language}|{text}".encode()).hexdigest()
        path = os.path.join(settings.audio_dir, "tts", f"{key}.wav")
        try:
            if os.path.exists(path):
                with open(path, "rb") as f:
                    return base64.b64encode(f.read()).decode(), name
            wav = mod.tts(text, language)
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(wav)
            except OSError:
                pass
            return base64.b64encode(wav).decode(), name
        except ProviderError as e:
            log.warning("%s TTS failed: %s", name, e)
    return None, None
