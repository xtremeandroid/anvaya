"""classify(): Gemini strict JSON first, keyword classifier on any failure.
Red-flag detection is always unioned in from keywords — it never depends on the LLM."""
import logging

from pydantic import ValidationError

from app.engine import keywords as kw
from app.providers import ProviderError, gemini, llm
from app.schemas import NLUContext, NLUResult

log = logging.getLogger("anvaya.nlu")

EXPECT_HELP = {
    "yes_no": "Patient answers a yes/no question. intent: yes | no | later (wants to talk later) | concern | off_topic | unclear.",
    "confirm": "Patient confirms a read-back. intent: yes | no | number (they say a different number, put it in value) | correction | unclear.",
    "dose": ("Patient says whether they took the CURRENT medicine. intent: taken | not_taken | partial | pending (will take now) | "
             "correction (changes an earlier answer about a medicine; set medicine_id and status) | concern | off_topic | unclear. "
             "status: taken | missed | partial | pending | unclear."),
    "reason": "Patient explains why a dose was missed. intent: reason. reason: forgot | side_effect | ran_out | felt_fine | other. Put side-effect symptoms in symptoms (English, snake_case e.g. dizziness, nausea).",
    "since": "Patient says since when a symptom started. intent: reason. Put the duration text in translation_en.",
    "wellbeing": "Patient describes sleep/appetite/energy. intent: wellbeing. wellbeing_ok: true if fine, false otherwise. Add symptoms if any.",
    "number": "Patient says a count of tablets. intent: number, value = the number. If unsure, intent unclear.",
    "concern": "Patient describes a health concern. intent: concern (or no if they have nothing more to say). List symptoms in English snake_case.",
}


def _prompt(text: str, ctx: NLUContext) -> str:
    meds = "\n".join(f"- id {m.id}: {m.brand} ({m.generic}), for {m.purpose}, looks like '{m.look}', also called {', '.join(m.aliases) or '-'}"
                     for m in ctx.medicines)
    return f"""You classify one spoken answer from an elderly Indian patient during a medicine check-in call.
Patient's set language: {ctx.language}. They may mix Hindi/Marathi/Tamil/English, have accents, and STT may misspell words.
Anvaya asked: "{ctx.question}"
Current medicine id: {ctx.current_medicine_id}
Patient's medicines:
{meds or '- none'}

Task: {EXPECT_HELP[ctx.expect]}
Rules:
- Return ONLY JSON matching the schema.
- If the patient corrects themselves mid-sentence, the LAST statement wins.
- medicine_id must be one of the ids above or null. Never invent one.
- confidence 0..1: below 0.6 if you are not sure what they meant. Never guess.
- symptoms: English snake_case. Always include chest_pain, breathlessness, fainting, confusion, blood_in_cough if mentioned.
- value: any number spoken (tablet count, sugar or BP reading), as a number.
- translation_en: faithful English translation of what the patient said.
{_ack_rule(ctx)}Patient said: "{text}"
"""


ACK_EXPECT = {"reason", "wellbeing", "concern"}
ACK_SCRIPT = {"hi": "Roman-script Hindi (Hinglish), e.g. 'Achha, aaj bhookh kam lagi.'",
              "mr": "Roman-script Marathi, e.g. 'Achha, aaj bhook kami laagli.'",
              "ta": "Tamil script, e.g. 'சரி, இன்னைக்கு பசி கம்மியா இருக்கு.'",
              "en": "simple English, e.g. 'I see, you had less appetite today.'"}


def _ack_rule(ctx: NLUContext) -> str:
    if ctx.expect not in ACK_EXPECT:
        return ""
    return (f"- ack: what Anvaya (a kind woman; use feminine verb forms) says back first, in {ACK_SCRIPT.get(ctx.language, ACK_SCRIPT['hi'])} "
            "ONE short warm sentence, max 12 words: reflect what they said and add a little empathy "
            "(e.g. 'Achha, aaj bhookh kam lagi, samajh sakti hoon.' or 'Yeh sunke bura laga.'). Speak to an elder "
            "respectfully with 'aap' — never call them beta/beti, even if they call you that. "
            "It must NOT ask a question, give any advice or reassurance, mention any medicine, dose, number, test, doctor "
            "or disease. It may say she will tell their family. If they only said they are fine, ack is null. "
            "ack_en: its English translation.\n")



FAST_EXPECT = {"yes_no", "dose", "number", "confirm"}
FAST_MAX_WORDS = 6
# Free-text answers: keywords decide the next question; translation is filled in later (translate_later).
LATER_EXPECT = {"reason", "since", "wellbeing", "concern"}
LATER_MIN_CONF = 0.8
LATER_MAX_WORDS = 12


def _fast_ok(text: str, ctx: NLUContext, r: NLUResult) -> bool:
    """Short, confident answers that need no English quote are settled by keywords alone.

    Gemini costs 2-7 s per turn; a clear "haan le li" doesn't need it. Anything with a symptom,
    a concern or a long/ambiguous sentence still goes to the LLM (it also supplies the translation)."""
    words = len(kw.norm(text).split())
    if ctx.expect in LATER_EXPECT:
        # A problem/symptom/concern goes to the LLM when one is configured: it also writes Anvaya's
        # acknowledgement, so she answers what was said instead of a fixed "likh liya".
        problem = ctx.expect in ACK_EXPECT and not (ctx.expect == "wellbeing" and r.wellbeing_ok is True)
        if problem and llm.available():
            return False
        return r.intent != "unclear" and r.confidence >= LATER_MIN_CONF and words <= LATER_MAX_WORDS
    if r.confidence < 0.85 or r.intent in ("unclear", "concern") or r.symptoms:
        return False
    if len(kw.norm(text).split()) > FAST_MAX_WORDS:
        return False
    return ctx.expect in FAST_EXPECT or (ctx.expect == "wellbeing" and r.wellbeing_ok is True)


def classify(text: str, ctx: NLUContext) -> NLUResult:
    fallback = kw.classify_keywords(text, ctx)
    if not (text or "").strip():
        return fallback
    result = fallback
    if _fast_ok(text, ctx, fallback):
        log.info("nlu fast path (%s): %r -> %s", ctx.expect, text, fallback.intent)
    elif llm.available():
        try:
            data = llm.generate_json(_prompt(text, ctx), NLUResult)
            if isinstance(data, dict) and data.get("confidence") is None:
                # LLM omitted confidence: borrow the keyword engine's, else a neutral pass
                data["confidence"] = fallback.confidence if fallback.intent != "unclear" else 0.7
            result = NLUResult.model_validate(data)
        except (ProviderError, ValidationError, TypeError, ValueError) as e:
            log.info("NLU fallback to keywords: %s", e)
            result = fallback
    ids = {m.id for m in ctx.medicines}
    if result.medicine_id is not None and result.medicine_id not in ids:
        result.medicine_id = None
    result.symptoms = list(dict.fromkeys([*kw.detect_red_flags(text), *result.symptoms]))
    if result.value is None and ctx.expect in ("number", "confirm"):
        result.value = fallback.value
    return result


def translate(text: str, lang: str) -> str | None:
    if lang == "en":
        return text
    if not llm.available() or not (text or "").strip():
        return None
    try:
        return llm.generate_text(f"Translate this spoken {gemini.LANG_NAMES.get(lang, lang)} sentence from an elderly patient "
                                    f"into simple English. Output only the translation.\n{text}")
    except ProviderError:
        return None
