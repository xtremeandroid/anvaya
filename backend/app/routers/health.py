from fastapi import APIRouter

from app.providers import llm, speech

router = APIRouter()


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/health/providers")
def providers():
    return {"stt": speech.stt_providers(), "tts": speech.tts_provider(),
            "nlu": llm.name()}
