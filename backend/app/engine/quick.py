"""Instant understanding for exact short answers ("haan", "nahi", "le li", "theek hai").

Most of a call is one-word answers; sending them to an LLM costs ~1.5 s each. Only an EXACT match of the
whole utterance counts — "haan par ghutne mein dard hai" or "nahi li, bhool gayi" still go to the LLM,
which also notes side remarks and reasons."""
import re

from app.schemas import NLUContext, NLUResult


def _norm(text: str) -> str:
    t = re.sub(r"[^\w\s஀-௿ऀ-ॿ]", " ", (text or "").lower())
    return re.sub(r"\s+", " ", t).strip()


YES = {"haan", "han", "haa", "ha", "haan ji", "haanji", "ji", "ji haan", "hanji", "haan haan", "bilkul", "haan bilkul",
       "haan bolo", "bolo", "boliye", "haan boliye", "theek hai", "thik hai", "haan theek hai", "sahi hai", "haan sahi hai",
       "ok", "okay", "achha", "acha", "hmm haan", "ho", "hoy", "ho na", "yes", "yeah", "yes please", "sure",
       "ஆமா", "ஆமாம்", "சரி", "சொல்லுங்க", "aama", "aamam", "sari"}
NO = {"nahi", "nahin", "nai", "na", "no", "nahi ji", "ji nahi", "nako", "illai", "illa", "இல்லை", "இல்ல"}
TAKEN = {"le li", "le liya", "haan le li", "haan le liya", "li", "haan li", "kha li", "haan kha li", "le li hai",
         "le li thi", "ghetli", "ho ghetli", "took it", "yes i took it", "சாப்பிட்டேன்", "ஆமா சாப்பிட்டேன்", "போட்டேன்"}
NOT_TAKEN = {"nahi li", "nahin li", "nahi li hai", "nahi khayi", "nahi ghetli", "didn't take", "no i didn't",
             "சாப்பிடல", "சாப்பிடலை", "போடல"}
FINE = {"theek", "theek hai", "thik hai", "achhi", "achhi thi", "achhi hai", "achha", "badhiya", "badiya", "bahut achhi",
        "sab theek", "sab theek hai", "theek thi", "haan theek hai", "bari", "changli", "fine", "good", "okay", "ok",
        "நல்லா", "நல்லா இருக்கு", "பரவாயில்லை", "சரி"}


def quick(text: str, ctx: NLUContext) -> NLUResult | None:
    t = _norm(text)
    if not t:
        return None
    if ctx.expect in ("yes_no", "confirm"):
        if t in YES or t in TAKEN:
            return NLUResult(intent="yes", confidence=0.95)
        if t in NO:
            return NLUResult(intent="no", confidence=0.95)
    if ctx.expect == "dose":
        if t in YES or t in TAKEN:
            return NLUResult(intent="taken", status="taken", medicine_id=ctx.current_medicine_id, confidence=0.95)
        if t in NO or t in NOT_TAKEN:
            return NLUResult(intent="not_taken", status="missed", medicine_id=ctx.current_medicine_id, confidence=0.95)
    if ctx.expect == "wellbeing" and t in FINE:
        return NLUResult(intent="wellbeing", wellbeing_ok=True, confidence=0.95)
    return None
