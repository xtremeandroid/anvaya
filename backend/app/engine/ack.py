"""Guard for Anvaya's AI-written acknowledgement ("Achha, aaj bhookh kam lagi.").

The LLM may only *reflect* what the patient said. Anything that could read as care advice, a diagnosis,
a medicine instruction or a question is rejected and Anvaya falls back to a fixed template."""
import re

MAX_WORDS = 15
MAX_CHARS = 140
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
TAMIL = re.compile(r"[஀-௿]")
# substrings, matched on lowercase text (Roman Hindi/Marathi, English, Tamil)
BANNED = [
    # medicines / dosing
    "dawai", "dawa", "goli", "golya", "tablet", "medicine", "capsule", "dose", "injection", "insulin", "aushadh",
    "மாத்திரை", "மருந்து", "ஊசி",
    # advice / instructions / promises
    "lijiye", "lijie", "kijiye", "kijie", "kariye", "karein", "karen ", "karo", "khaiye", "khao", "piyo", "peejiye",
    "band kar", "chhod dijiye", "chhod do", "chhodiye", "chhod de ", "rok ", "mat ", "zaroor", "chahiye", "should", "must", "try ", "take ", "stop", "avoid",
    "theek ho jayega", "ho jayega", "don't worry", "chinta mat", "ghabraiye", "ghya", "kara ", "please",
    "doctor", "daktar", "hospital", "test", "check", "டாக்டர்", "மருத்துவ", "சாப்பிடுங்க", "எடுத்துக்கோங்க",
    # disrespectful for an elder (the patient may call Anvaya "beta"; she must not mirror it)
    "beta", "bachche",
    # diagnoses / clinical words
    "diabetes", "sugar", "shugar", "bp", "pressure", "thyroid", "cancer", "infection", "heart", "attack", "stroke",
    "tb", "बीमारी", "bimari", "beemari", "சுகர்",
    "108",
]


def safe_ack(text: str | None, lang: str, medicine_names: list[str] = ()) -> str | None:
    t = (text or "").strip()
    if not t or len(t) > MAX_CHARS or len(t.split()) > MAX_WORDS:
        return None
    if "?" in t or _bad_number(t):
        return None
    if lang == "ta" and not TAMIL.search(t):
        return None
    if lang in ("hi", "mr", "en") and (DEVANAGARI.search(t) or TAMIL.search(t)):
        return None
    low = t.lower()
    if any(_hit(low, b) for b in BANNED) or ADDRESS_BETI.search(low):
        return None
    if any(m and _hit(low, m.lower()) for m in medicine_names):
        return None
    return t


def _hit(low: str, word: str) -> bool:
    """Latin words must start at a word boundary ("himmat" is not "mat"); suffixes still match
    ("dawaiyan"). Tamil/other scripts: plain substring."""
    w = word.strip()
    if not w:
        return False
    if re.match(r"[a-z]", w):
        return re.search(r"(?<![a-z])" + re.escape(w), low) is not None
    return w in low


# "Achha beti, ..." addresses the elder as a child; "aapki beti ko bata dungi" (their daughter) is fine.
ADDRESS_BETI = re.compile(r"(?<![a-z])beti(?![a-z])(?!\s+ko)")


TIME_UNIT = r"(ghant\w*|din\w*|haft\w*|mahin\w*|saal|minat\w*|minute\w*|hours?|days?|weeks?|months?|years?|" \
            r"divas|aathavd\w*|vars\w*|மணி\w*|நாள்\w*|வாரம்\w*)"


def _bad_number(t: str) -> bool:
    """A number may only echo a duration the patient gave ("sirf 4 ghante", "2 din se"); never a count or dose."""
    for m in re.finditer(r"\d+", t):
        if not re.match(r"\s*" + TIME_UNIT + r"(?![a-z])", t[m.end():].lower()):
            return True
    return False
