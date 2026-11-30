import pytest

from app.engine import keywords as kw
from app.engine import templates
from app.schemas import MedInfo, NLUContext

MEDS = [
    MedInfo(id=1, brand="Metformin", generic="metformin", purpose="sugar", look="safed gol goli",
            aliases=["metphormin", "sugar wali", "sugar ki goli"]),
    MedInfo(id=2, brand="Amlodipine", generic="amlodipine", purpose="BP", look="chhoti peeli goli",
            aliases=["bp wali", "amlo"]),
    MedInfo(id=3, brand="Thyroxine", generic="levothyroxine", purpose="thyroid", look="chhoti gulabi goli",
            aliases=["thyroid wali"]),
]


def ctx(expect, lang="hi"):
    return NLUContext(language=lang, expect=expect, medicines=MEDS, current_medicine_id=1)


@pytest.mark.parametrize("text,status", [
    ("haan le li", "taken"), ("abhi leta hoon", "pending"), ("ek hi li", "partial"), ("nahi li", "missed"),
    ("haan... nahi nahi, nahi li", "missed"), ("ஆமா சாப்பிட்டேன்", "taken"), ("இல்லை", "missed"),
    ("yes I took it", "taken"),
])
def test_dose_status(text, status):
    lang = "ta" if any("஀" <= c <= "௿" for c in text) else "hi"
    r = kw.classify_keywords(text, ctx("dose", lang))
    assert r.status == status
    assert r.confidence >= 0.6


def test_later():
    assert kw.classify_keywords("baad mein", ctx("yes_no")).intent == "later"


def test_yes_no():
    assert kw.classify_keywords("haan bolo", ctx("yes_no")).intent == "yes"
    assert kw.classify_keywords("nahi abhi nahi", ctx("yes_no")).intent in ("no", "later")


@pytest.mark.parametrize("text,reason", [
    ("chakkar aata hai isse", "side_effect"), ("bhool gayi", "forgot"), ("khatam ho gayi", "ran_out"),
    ("theek lag raha tha", "felt_fine"),
])
def test_reasons(text, reason):
    r = kw.classify_keywords(text, ctx("reason"))
    assert r.reason == reason


def test_side_effect_symptom():
    assert "dizziness" in kw.classify_keywords("chakkar aata hai isse", ctx("reason")).symptoms


def test_unclear_low_confidence():
    assert kw.classify_keywords("hmm", ctx("dose")).confidence < 0.6


def test_wellbeing():
    assert kw.classify_keywords("theek", ctx("wellbeing")).wellbeing_ok is True
    assert kw.classify_keywords("neend nahi aayi", ctx("wellbeing")).wellbeing_ok is False


@pytest.mark.parametrize("text,lang,n", [
    ("das", "hi", 10), ("ek sau chaalees", "hi", 140), ("pathu", "ta", 10), ("பத்து", "ta", 10),
    ("140", "hi", 140), ("das goliyan hain", "hi", 10), ("twelve", "en", 12), ("pandrah", "hi", 15),
])
def test_parse_number(text, lang, n):
    assert kw.parse_number(text, lang) == n


def test_parse_number_none():
    assert kw.parse_number("pata nahi", "hi") is None


def test_number_words():
    assert kw.number_words(140, "hi") == "Ek sau chaalees"
    assert kw.number_words(10, "hi") == "Das"


def test_number_intent():
    r = kw.classify_keywords("das", ctx("number"))
    assert r.intent == "number" and r.value == 10


def test_red_flags():
    assert kw.detect_red_flags("seene mein dard ho raha hai") == ["chest_pain"]
    assert kw.detect_red_flags("மூச்சு வாங்குது") == ["breathlessness"]
    assert kw.detect_red_flags("neend theek aayi") == []
    assert kw.detect_red_flags("saans phool rahi hai") == ["breathlessness"]


def test_reading_out_of_limits():
    limits = {"sugar_max": 250, "sugar_min": 70, "bp_sys_max": 160, "bp_sys_min": 90}
    assert kw.reading_out_of_limits("sugar 320 aaya", 320, limits) == "sugar_high"
    assert kw.reading_out_of_limits("sugar 120 aaya", 120, limits) is None
    assert kw.reading_out_of_limits("bp 190 hai", 190, limits) == "bp_high"


def test_fuzzy_medicine():
    assert kw.fuzzy_medicine("metphormin", MEDS)[0] == 1
    assert kw.fuzzy_medicine("sugar wali", MEDS)[0] == 1
    assert kw.fuzzy_medicine("bp wali nahi li", MEDS)[0] == 2


def test_correction():
    r = kw.classify_keywords("nahi nahi, metformin nahi li", ctx("dose"))
    assert r.intent == "correction" or (r.medicine_id == 1 and r.status == "missed")


def test_templates():
    assert templates.line("hi", "ask_dose", brand="Metformin", look="safed gol goli")[0] == "Metformin, safed gol goli, le li?"
    for lang in ("hi", "ta", "mr", "en"):
        for key in templates.KEYS:
            assert key in templates.LINES[lang], (lang, key)


# --- short Hindi "yes" words mid-call (were re-asked in a loop when Gemini was down) -------------
import pytest
from app.engine.keywords import classify_keywords
from app.schemas import NLUContext


@pytest.mark.parametrize("word", ["Haan.", "Haan ji.", "Ha.", "Ji.", "Bilkul.", "Yes.", "Okay.", "Achha.", "Theek hai."])
def test_wellbeing_accepts_plain_yes(word):
    r = classify_keywords(word, NLUContext(language="hi", expect="wellbeing"))
    assert r.intent == "wellbeing" and r.wellbeing_ok is True and r.confidence >= 0.85


@pytest.mark.parametrize("word", ["Nahi.", "Nahi, bilkul nahi.", "Neend nahi aayi."])
def test_wellbeing_plain_no_is_not_ok(word):
    r = classify_keywords(word, NLUContext(language="hi", expect="wellbeing"))
    assert r.wellbeing_ok is False


@pytest.mark.parametrize("expect", ["yes_no", "confirm"])
@pytest.mark.parametrize("word", ["Ha.", "Achha.", "Hmm.", "Hmm haan.", "Okay.", "Acha theek hai."])
def test_soft_yes_for_questions(expect, word):
    assert classify_keywords(word, NLUContext(language="hi", expect=expect)).intent == "yes"


def test_ha_counts_as_taken_but_hmm_does_not_record_a_dose():
    assert classify_keywords("Ha.", NLUContext(language="hi", expect="dose")).status == "taken"
    assert classify_keywords("Hmm.", NLUContext(language="hi", expect="dose")).intent == "unclear"
