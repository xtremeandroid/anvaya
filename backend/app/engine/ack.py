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
    " beta", "beta,", "beti", "bachche",
    # diagnoses / clinical words
    "diabetes", "sugar", "shugar", "bp", "pressure", "thyroid", "cancer", "infection", "heart", "attack", "stroke",
    "tb", "बीमारी", "bimari", "beemari", "சுகர்",
    "108",
]


def safe_ack(text: str | None, lang: str, medicine_names: list[str] = ()) -> str | None:
    t = (text or "").strip()
    if not t or len(t) > MAX_CHARS or len(t.split()) > MAX_WORDS:
        return None
    if "?" in t or re.search(r"\d", t):
        return None
    if lang == "ta" and not TAMIL.search(t):
        return None
    if lang in ("hi", "mr", "en") and (DEVANAGARI.search(t) or TAMIL.search(t)):
        return None
    low = f" {t.lower()} "
    if any(b in low for b in BANNED):
        return None
    if any(m and m.lower() in low for m in medicine_names):
        return None
    return t
