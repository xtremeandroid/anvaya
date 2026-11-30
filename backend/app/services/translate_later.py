"""Fill in English translations after the turn has been answered.

Symptom answers used to wait 3-10 s on Gemini just to get an English quote for the report.
The call now moves on immediately and this fills `quote_en` (and the alert text) a moment later."""
import logging
import threading

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.engine import nlu
from app.models import Alert, Call, Patient, Symptom

log = logging.getLogger("anvaya.translate_later")


def run(db: Session, call_id: int) -> None:
    call = db.get(Call, call_id)
    if not call:
        return
    lang = db.get(Patient, call.patient_id).language
    alerts = db.query(Alert).filter_by(call_id=call_id).all()
    for s in db.query(Symptom).filter(Symptom.call_id == call_id, Symptom.quote_en.is_(None), Symptom.quote.isnot(None)):
        en = nlu.translate(s.quote, lang)
        if not en:
            continue
        s.quote_en = en
        for a in alerts:
            if f'"{s.quote}"' in a.message:
                a.message = a.message.replace(f'"{s.quote}"', f'"{en}"')
    db.commit()


def schedule(call_id: int) -> None:
    def _bg():
        try:
            with SessionLocal() as db:
                run(db, call_id)
        except Exception as e:  # noqa: BLE001 — best effort; the original-language quote is already saved
            log.warning("background translation failed for call %s: %s", call_id, e)
    threading.Thread(target=_bg, daemon=True).start()
