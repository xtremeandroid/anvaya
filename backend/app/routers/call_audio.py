"""Turns a /turn request into patient text: uploaded audio -> server STT chain; or browser-recognized text."""
import os

from fastapi import HTTPException

from app.config import settings
from app.models import Medicine
from app.providers import ProviderError, speech


def _hints(db, call) -> list[str]:
    meds = db.query(Medicine).filter_by(patient_id=call.patient_id, active=True).all()
    words = ["haan", "nahi", "le li", "baad mein", "goli", "dawai", "theek", "chakkar", "sugar", "BP"]
    for m in meds:
        words += [m.brand, m.generic, m.purpose, m.look_hi, m.look_en, *(m.aliases or [])]
    return [w for w in dict.fromkeys(words) if w]


async def resolve_text(db, call, audio, text, stt_provider, event):
    if event != "speech":
        return None, None, 1.0
    if audio is None:
        return text or "", stt_provider or "browser", 1.0
    wav = await audio.read()
    try:
        d = os.path.join(settings.audio_dir, str(call.id))
        os.makedirs(d, exist_ok=True)
        n = len([t for t in (call.transcript or []) if t["speaker"] == "patient"]) + 1
        with open(os.path.join(d, f"{n}.wav"), "wb") as f:
            f.write(wav)
        call.audio_path = d
    except OSError:
        pass
    from app.models import Patient
    lang = db.get(Patient, call.patient_id).language
    try:
        txt, provider = speech.stt(wav, lang, _hints(db, call), call.transcript, call.id)
    except ProviderError:
        raise HTTPException(424, "no_server_stt")
    return txt, provider, 1.0
