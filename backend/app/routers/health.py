from fastapi import APIRouter

from app.providers import gemini, speech

router = APIRouter()


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/health/providers")
def providers():
    return {"stt": speech.stt_providers(), "tts": speech.tts_provider(),
            "nlu": "gemini" if gemini.available() else "keywords"}
