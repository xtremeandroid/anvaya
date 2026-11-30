"""Every line Anvaya speaks. Lines are fixed templates (never LLM-generated) so the
language and the safety wording stay exactly as designed. Each entry: (text, english_gloss)."""

LINES: dict[str, dict[str, tuple[str, str]]] = {
    "hi": {
        "greeting_outbound": ("Namaste {honorific}, main Anvaya. {slot_word} ki dawai ka samay ho gaya. Do minute baat karein?",
                              "Hello {honorific}, I'm Anvaya. It's time for your {slot_en} medicines. Can we talk for two minutes?"),
        "greeting_inbound": ("Namaste {honorific}, main Anvaya. Boliye, kya baat hai?",
                             "Hello {honorific}, I'm Anvaya. Tell me, what's the matter?"),
        "ask_dose": ("{brand}, {look}, le li?", "{brand}, {look_en}, taken?"),
        "ask_dose_simple": ("Sirf haan ya na boliye, {brand} li?", "Just say yes or no, did you take {brand}?"),
        "ask_reason": ("Koi baat nahi. Kyun reh gayi?", "That's okay. Why was it missed?"),
        "ask_since": ("Kab se?", "Since when?"),
        "ask_sleep": ("Neend kaisi aayi?", "How did you sleep?"),
        "ask_appetite": ("Bhookh theek hai?", "Is your appetite okay?"),
        "ask_energy": ("Aaj taakat kaisi lag rahi hai?", "How is your energy today?"),
        "wellbeing_followup": ("Thoda batayiye, kya pareshani hai?", "Tell me a little, what's the trouble?"),
        "ask_stock": ("{brand}, {look}. Kitni goliyan bachi hain?", "{brand}, the {look_en}. How many tablets are left?"),
        "ask_dose_check": ("Toh {brand} li ya nahi?", "So, did you take {brand} or not?"),
        "confirm_number": ("{number_words} goliyan. Sahi?", "{number} tablets. Correct?"),
        "close_summary": ("Maine likha: aaj {summary}. Yeh sahi hai?", "I noted: today {summary_en}. Is that right?"),
        "close_next": ("Dhanyavaad. Agli baat {next_time}.", "Thank you. We'll talk next {next_time_en}."),
        "ask_which_wrong": ("Kaunsi dawai galat likhi? Dawai ka naam boliye.", "Which medicine did I get wrong? Say its name."),
        "bye_later": ("Theek hai, main aadhe ghante baad phir call karungi. Namaste.", "Okay, I'll call again in half an hour. Goodbye."),
        "are_you_there": ("Aap sun rahe hain?", "Are you there?"),
        "bye_silence": ("Lagta hai abhi baat nahi ho paa rahi. Main thodi der mein phir call karungi. Namaste.",
                        "Looks like we can't talk right now. I'll call again shortly. Goodbye."),
        "noisy": ("Thoda phone ke paas aaiye.", "Please come a little closer to the phone."),
        "off_topic": ("Achha, samajh gayi. Chaliye dawai ki baat poori kar lete hain.",
                      "I see, understood. Let's finish talking about your medicines."),
        "red_flag": ("Yeh zaroori hai. Main abhi aapke {relation_word} ko bata rahi hoon. Takleef badhe toh 108 par call karein.",
                     "This is important. I'm telling your {relation_en} right now. If it gets worse, call 108."),
        "ask_concern": ("Boliye, kya takleef hai?", "Tell me, what's troubling you?"),
        "anything_else": ("Likh liya. Aur kuch batana hai?", "Noted. Anything else?"),
        "anything_else_q": ("Aur kuch batana hai?", "Anything else?"),
        "concern_recorded": ("Theek hai. Maine sab likh liya aur aapke {relation_word} ko bata dungi. Namaste.",
                             "Okay. I've noted everything and will tell your {relation_en}. Goodbye."),
        "pending_ok": ("Theek hai, abhi le lijiye. Main bees minute baad phir poochhungi.",
                       "Okay, please take it now. I'll ask again in twenty minutes."),
        "correction_readback": ("Theek hai, badal diya. {brand} {status_word}.", "Okay, changed. {brand}: {status_en}."),
        "unclear_saved": ("Koi baat nahi, main aapke {relation_word} ko bata dungi.", "That's okay, I'll let your {relation_en} know."),
        "reask": ("Maaf kijiye, phir se boliye?", "Sorry, could you say that again?"),
        "say_yes_no": ("Sirf haan ya na boliye.", "Just say yes or no."),
        "noted": ("Theek hai, likh liya.", "Okay, noted."),
    },
    "ta": {
        "greeting_outbound": ("வணக்கம் {honorific}, நான் அன்வயா. {slot_word} மாத்திரை நேரம் ஆச்சு. இரண்டு நிமிஷம் பேசலாமா?",
                              "Hello {honorific}, I'm Anvaya. It's time for your {slot_en} medicines. Can we talk for two minutes?"),
        "greeting_inbound": ("வணக்கம் {honorific}, நான் அன்வயா. சொல்லுங்க, என்ன விஷயம்?",
                             "Hello {honorific}, I'm Anvaya. Tell me, what's the matter?"),
        "ask_dose": ("{brand}, {look}, சாப்பிட்டீங்களா?", "{brand}, {look_en}, taken?"),
        "ask_dose_simple": ("ஆமா இல்லை மட்டும் சொல்லுங்க, {brand} சாப்பிட்டீங்களா?", "Just say yes or no, did you take {brand}?"),
        "ask_reason": ("பரவாயில்லை. ஏன் விட்டுப்போச்சு?", "That's okay. Why was it missed?"),
        "ask_since": ("எப்போதிலிருந்து?", "Since when?"),
        "ask_sleep": ("தூக்கம் எப்படி இருந்தது?", "How did you sleep?"),
        "ask_appetite": ("பசி சரியா இருக்கா?", "Is your appetite okay?"),
        "ask_energy": ("இன்னைக்கு உடம்பு தெம்பா இருக்கா?", "How is your energy today?"),
        "wellbeing_followup": ("கொஞ்சம் சொல்லுங்க, என்ன பிரச்சனை?", "Tell me a little, what's the trouble?"),
        "ask_stock": ("{brand}, {look}. இன்னும் எத்தனை மாத்திரை இருக்கு?", "{brand}, the {look_en}. How many tablets are left?"),
        "ask_dose_check": ("அப்போ {brand} சாப்பிட்டீங்களா இல்லையா?", "So, did you take {brand} or not?"),
        "confirm_number": ("{number_words} மாத்திரை. சரியா?", "{number} tablets. Correct?"),
        "close_summary": ("நான் எழுதினது: இன்னைக்கு {summary}. இது சரியா?", "I noted: today {summary_en}. Is that right?"),
        "close_next": ("நன்றி. அடுத்து {next_time} பேசலாம்.", "Thank you. We'll talk next {next_time_en}."),
        "ask_which_wrong": ("எந்த மாத்திரை தப்பா எழுதினேன்? பெயர் சொல்லுங்க.", "Which medicine did I get wrong? Say its name."),
        "bye_later": ("சரி, அரை மணி நேரம் கழிச்சு மறுபடி கூப்பிடுறேன். வணக்கம்.", "Okay, I'll call again in half an hour. Goodbye."),
        "are_you_there": ("கேக்குதா?", "Are you there?"),
        "bye_silence": ("இப்போ பேச முடியலை போல. கொஞ்ச நேரத்துல மறுபடி கூப்பிடுறேன். வணக்கம்.",
                        "Looks like we can't talk right now. I'll call again shortly. Goodbye."),
        "noisy": ("கொஞ்சம் போன் கிட்ட வாங்க.", "Please come a little closer to the phone."),
        "off_topic": ("சரி, புரியுது. மாத்திரை பத்தி முடிச்சிடலாம்.", "I see, understood. Let's finish talking about your medicines."),
        "red_flag": ("இது முக்கியம். நான் இப்போதே உங்கள் {relation_word} சொல்கிறேன். அதிகமானால் 108-க்கு அழையுங்கள்.",
                     "This is important. I'm telling your {relation_en} right now. If it gets worse, call 108."),
        "ask_concern": ("சொல்லுங்க, என்ன தொந்தரவு?", "Tell me, what's troubling you?"),
        "anything_else": ("எழுதிக்கிட்டேன். வேற ஏதாவது சொல்லணுமா?", "Noted. Anything else?"),
        "anything_else_q": ("வேற ஏதாவது சொல்லணுமா?", "Anything else?"),
        "concern_recorded": ("சரி. எல்லாம் எழுதிக்கிட்டேன், உங்கள் {relation_word} சொல்கிறேன். வணக்கம்.",
                             "Okay. I've noted everything and will tell your {relation_en}. Goodbye."),
        "pending_ok": ("சரி, இப்போ சாப்பிடுங்க. இருபது நிமிஷம் கழிச்சு மறுபடி கேக்குறேன்.",
                       "Okay, please take it now. I'll ask again in twenty minutes."),
        "correction_readback": ("சரி, மாத்திட்டேன். {brand} {status_word}.", "Okay, changed. {brand}: {status_en}."),
        "unclear_saved": ("பரவாயில்லை, உங்கள் {relation_word} சொல்லிடுறேன்.", "That's okay, I'll let your {relation_en} know."),
        "reask": ("மன்னிக்கவும், மறுபடி சொல்லுங்க?", "Sorry, could you say that again?"),
        "say_yes_no": ("ஆமா இல்லை மட்டும் சொல்லுங்க.", "Just say yes or no."),
        "noted": ("சரி, எழுதிக்கிட்டேன்.", "Okay, noted."),
    },
    "mr": {
        "greeting_outbound": ("Namaskar {honorific}, mi Anvaya. {slot_word} aushadhachi vel jhali. Don minute bolaycha?",
                              "Hello {honorific}, I'm Anvaya. It's time for your {slot_en} medicines. Can we talk for two minutes?"),
        "greeting_inbound": ("Namaskar {honorific}, mi Anvaya. Sanga, kay jhala?", "Hello {honorific}, I'm Anvaya. Tell me, what's the matter?"),
        "ask_dose": ("{brand}, {look}, ghetli ka?", "{brand}, {look_en}, taken?"),
        "ask_dose_simple": ("Fakta ho kiva nahi sanga, {brand} ghetli ka?", "Just say yes or no, did you take {brand}?"),
        "ask_reason": ("Kahi harkat nahi. Ka rahili?", "That's okay. Why was it missed?"),
        "ask_since": ("Kadhipasun?", "Since when?"),
        "ask_sleep": ("Jhop kashi jhali?", "How did you sleep?"),
        "ask_appetite": ("Bhuk barobar aahe ka?", "Is your appetite okay?"),
        "ask_energy": ("Aaj takad kashi vatatey?", "How is your energy today?"),
        "wellbeing_followup": ("Thoda sanga, kay tras aahe?", "Tell me a little, what's the trouble?"),
        "ask_stock": ("{brand}, {look}. Kiti golya urlya aahet?", "{brand}, the {look_en}. How many tablets are left?"),
        "ask_dose_check": ("Mag {brand} ghetli ka nahi?", "So, did you take {brand} or not?"),
        "confirm_number": ("{number_words} golya. Barobar?", "{number} tablets. Correct?"),
        "close_summary": ("Mi lihila: aaj {summary}. He barobar aahe ka?", "I noted: today {summary_en}. Is that right?"),
        "close_next": ("Dhanyavaad. Pudhcha bolna {next_time}.", "Thank you. We'll talk next {next_time_en}."),
        "ask_which_wrong": ("Konti aushadh chukichi lihili? Naav sanga.", "Which medicine did I get wrong? Say its name."),
        "bye_later": ("Theek aahe, ardhya tasane parat call karte. Namaskar.", "Okay, I'll call again in half an hour. Goodbye."),
        "are_you_there": ("Aikata ka?", "Are you there?"),
        "bye_silence": ("Atta bolna hot nahi vatatay. Thodya velane parat call karte. Namaskar.",
                        "Looks like we can't talk right now. I'll call again shortly. Goodbye."),
        "noisy": ("Thoda phone javal ya.", "Please come a little closer to the phone."),
        "off_topic": ("Achha, samajla. Chala aushadhanbaddal purna karu.", "I see, understood. Let's finish talking about your medicines."),
        "red_flag": ("He mahatvacha aahe. Mi atta tumchya {relation_word} sangte. Tras vadhla tar 108 la call kara.",
                     "This is important. I'm telling your {relation_en} right now. If it gets worse, call 108."),
        "ask_concern": ("Sanga, kay tras aahe?", "Tell me, what's troubling you?"),
        "anything_else": ("Lihun ghetla. Ajun kahi sangaycha aahe?", "Noted. Anything else?"),
        "anything_else_q": ("Ajun kahi sangaycha aahe?", "Anything else?"),
        "concern_recorded": ("Theek aahe. Sagla lihun ghetla, tumchya {relation_word} sangte. Namaskar.",
                             "Okay. I've noted everything and will tell your {relation_en}. Goodbye."),
        "pending_ok": ("Theek aahe, atta ghya. Vees minitani parat vicharte.", "Okay, please take it now. I'll ask again in twenty minutes."),
        "correction_readback": ("Theek aahe, badalla. {brand} {status_word}.", "Okay, changed. {brand}: {status_en}."),
        "unclear_saved": ("Harkat nahi, mi tumchya {relation_word} sangte.", "That's okay, I'll let your {relation_en} know."),
        "reask": ("Maaf kara, parat sangal ka?", "Sorry, could you say that again?"),
        "say_yes_no": ("Fakta ho kiva nahi sanga.", "Just say yes or no."),
        "noted": ("Theek aahe, lihun ghetla.", "Okay, noted."),
    },
    "en": {
        "greeting_outbound": ("Namaste {honorific}, I'm Anvaya. It's time for your {slot_word} medicines. Can we talk for two minutes?",
                              "Hello {honorific}, I'm Anvaya. It's time for your {slot_en} medicines. Can we talk for two minutes?"),
        "greeting_inbound": ("Namaste {honorific}, I'm Anvaya. Tell me, what's the matter?", "Hello {honorific}, I'm Anvaya. Tell me, what's the matter?"),
        "ask_dose": ("{brand}, {look}, did you take it?", "{brand}, {look_en}, taken?"),
        "ask_dose_simple": ("Just say yes or no. Did you take {brand}?", "Just say yes or no, did you take {brand}?"),
        "ask_reason": ("That's okay. Why was it missed?", "That's okay. Why was it missed?"),
        "ask_since": ("Since when?", "Since when?"),
        "ask_sleep": ("How did you sleep?", "How did you sleep?"),
        "ask_appetite": ("Is your appetite okay?", "Is your appetite okay?"),
        "ask_energy": ("How is your energy today?", "How is your energy today?"),
        "wellbeing_followup": ("Tell me a little, what's the trouble?", "Tell me a little, what's the trouble?"),
        "ask_stock": ("{brand}, the {look}. How many tablets are left?", "{brand}, the {look_en}. How many tablets are left?"),
        "ask_dose_check": ("So, did you take {brand} or not?", "So, did you take {brand} or not?"),
        "confirm_number": ("{number_words} tablets. Correct?", "{number} tablets. Correct?"),
        "close_summary": ("I noted: today {summary}. Is that right?", "I noted: today {summary_en}. Is that right?"),
        "close_next": ("Thank you. We'll talk next {next_time}.", "Thank you. We'll talk next {next_time_en}."),
        "ask_which_wrong": ("Which medicine did I get wrong? Please say its name.", "Which medicine did I get wrong? Say its name."),
        "bye_later": ("Okay, I'll call again in half an hour. Goodbye.", "Okay, I'll call again in half an hour. Goodbye."),
        "are_you_there": ("Are you there?", "Are you there?"),
        "bye_silence": ("Looks like we can't talk right now. I'll call again shortly. Goodbye.",
                        "Looks like we can't talk right now. I'll call again shortly. Goodbye."),
        "noisy": ("Please come a little closer to the phone.", "Please come a little closer to the phone."),
        "off_topic": ("I see. Let's finish talking about your medicines.", "I see, understood. Let's finish talking about your medicines."),
        "red_flag": ("This is important. I'm telling your {relation_word} right now. If it gets worse, call 108.",
                     "This is important. I'm telling your {relation_en} right now. If it gets worse, call 108."),
        "ask_concern": ("Tell me, what's troubling you?", "Tell me, what's troubling you?"),
        "anything_else": ("Noted. Anything else?", "Noted. Anything else?"),
        "anything_else_q": ("Anything else?", "Anything else?"),
        "concern_recorded": ("Okay. I've noted everything and will tell your {relation_word}. Goodbye.",
                             "Okay. I've noted everything and will tell your {relation_en}. Goodbye."),
        "pending_ok": ("Okay, please take it now. I'll ask again in twenty minutes.", "Okay, please take it now. I'll ask again in twenty minutes."),
        "correction_readback": ("Okay, changed. {brand}: {status_word}.", "Okay, changed. {brand}: {status_en}."),
        "unclear_saved": ("That's okay, I'll let your {relation_word} know.", "That's okay, I'll let your {relation_en} know."),
        "reask": ("Sorry, could you say that again?", "Sorry, could you say that again?"),
        "say_yes_no": ("Just say yes or no.", "Just say yes or no."),
        "noted": ("Okay, noted.", "Okay, noted."),
    },
}

KEYS = list(LINES["hi"].keys())

# Spoken the instant the patient stops talking, while the reply is being prepared (masks latency).
ACKS = {"hi": ["Achha.", "Hmm, theek hai."], "mr": ["Bara.", "Achha."],
        "ta": ["சரி.", "ம்ம், சரி."], "en": ["Okay.", "Mm-hmm."]}

SLOT_WORD = {"hi": {"morning": "Subah", "evening": "Shaam"}, "ta": {"morning": "காலை", "evening": "மாலை"},
             "mr": {"morning": "Sakalchya", "evening": "Sandhyakalchya"}, "en": {"morning": "morning", "evening": "evening"}}
RELATION_WORD = {"hi": {"son": "bete", "daughter": "beti", "other": "parivaar"},
                 "ta": {"son": "மகனுக்கு", "daughter": "மகளுக்கு", "other": "குடும்பத்தினருக்கு"},
                 "mr": {"son": "mulala", "daughter": "mulila", "other": "kutumbala"},
                 "en": {"son": "son", "daughter": "daughter", "other": "family"}}
STATUS_WORD = {"hi": {"taken": "li", "missed": "nahi li", "partial": "aadhi li", "unclear": "pata nahi", "pending": "baaki hai"},
               "ta": {"taken": "சாப்பிட்டீங்க", "missed": "சாப்பிடலை", "partial": "பாதி சாப்பிட்டீங்க", "unclear": "தெரியலை", "pending": "இன்னும் இல்லை"},
               "mr": {"taken": "ghetli", "missed": "nahi ghetli", "partial": "ardhi ghetli", "unclear": "mahit nahi", "pending": "baaki aahe"},
               "en": {"taken": "taken", "missed": "not taken", "partial": "partly taken", "unclear": "unclear", "pending": "pending"}}
REASON_WORD = {"hi": {"forgot": "bhoolne ki wajah se", "side_effect": "takleef ki wajah se", "ran_out": "khatam hone ki wajah se",
                      "felt_fine": "theek lagne ki wajah se", "other": ""},
               "ta": {"forgot": "மறந்ததால", "side_effect": "தொந்தரவால", "ran_out": "தீர்ந்ததால", "felt_fine": "நல்லா இருந்ததால", "other": ""},
               "mr": {"forgot": "visarlyamule", "side_effect": "trasamule", "ran_out": "sampalyamule", "felt_fine": "bara vatlyamule", "other": ""},
               "en": {"forgot": "because you forgot", "side_effect": "because of side effects", "ran_out": "because it ran out",
                      "felt_fine": "because you felt fine", "other": ""}}
# Spoken word for a recorded side effect, used in the read-back ("chakkar ki wajah se").
SYMPTOM_BECAUSE = {"hi": {"dizziness": "chakkar ki wajah se", "nausea": "ulti jaise lagne ki wajah se",
                          "stomach_pain": "pet dard ki wajah se", "headache": "sir dard ki wajah se", "weakness": "kamzori ki wajah se"},
                   "ta": {"dizziness": "தலைசுற்றலால", "nausea": "குமட்டலால", "stomach_pain": "வயிற்று வலியால",
                          "headache": "தலைவலியால", "weakness": "சோர்வால"},
                   "mr": {"dizziness": "chakkar mule", "nausea": "malmal mule", "stomach_pain": "pot dukhi mule",
                          "headache": "doke dukhi mule", "weakness": "ashaktapana mule"},
                   "en": {"dizziness": "because of dizziness", "nausea": "because of nausea", "stomach_pain": "because of stomach pain",
                          "headache": "because of headache", "weakness": "because of weakness"}}


class _Safe(dict):
    def __missing__(self, key):
        return ""


def line(lang: str, key: str, **kw) -> tuple[str, str]:
    table = LINES.get(lang, LINES["en"])
    text, en = table.get(key) or LINES["en"][key]
    return text.format_map(_Safe(kw)).strip(), en.format_map(_Safe(kw)).strip()


def time_words(lang: str, slot: str, hhmm: str) -> tuple[str, str]:
    h, m = map(int, hhmm.split(":"))
    h12 = h % 12 or 12
    mins = f":{m:02d}" if m else ""
    en = f"{'morning' if slot == 'morning' else 'evening'} at {h12}{mins} {'am' if h < 12 else 'pm'}"
    if lang == "hi":
        return f"{SLOT_WORD['hi'][slot].lower()} {h12}{mins} baje", en
    if lang == "ta":
        return f"{SLOT_WORD['ta'][slot]} {h12}{mins} மணிக்கு", en
    if lang == "mr":
        return f"{'sakali' if slot == 'morning' else 'sandhyakali'} {h12}{mins} vajta", en
    return en, en


def summary(lang: str, items: list[dict]) -> tuple[str, str]:
    """items: [{brand, status, reason, symptom}] -> ('Metformin li, Amlodipine nahi li, chakkar ki wajah se', english)."""
    parts, parts_en = [], []
    for it in items:
        st = it["status"]
        word = STATUS_WORD.get(lang, STATUS_WORD["en"]).get(st, st)
        p = f"{it['brand']} {word}" if lang != "en" else f"{it['brand']} {word}"
        p_en = f"{it['brand']} {STATUS_WORD['en'].get(st, st)}"
        if st in ("missed", "partial") and it.get("reason"):
            why = ""
            if it["reason"] == "side_effect" and it.get("symptom"):
                why = SYMPTOM_BECAUSE.get(lang, {}).get(it["symptom"], "")
            why = why or REASON_WORD.get(lang, REASON_WORD["en"]).get(it["reason"], "")
            why_en = (SYMPTOM_BECAUSE["en"].get(it.get("symptom") or "", "") if it["reason"] == "side_effect" else "") \
                or REASON_WORD["en"].get(it["reason"], "")
            if why:
                p += f", {why}"
            if why_en:
                p_en += f" {why_en}"
        parts.append(p)
        parts_en.append(p_en)
    return ", ".join(parts), "; ".join(parts_en)
