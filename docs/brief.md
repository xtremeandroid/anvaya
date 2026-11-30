# Anvaya — Original Product Brief

Anvaya: A Voice-First Companion for Patients on Long-Term Treatment

**The problem:** Millions of patients managing chronic conditions such as diabetes, hypertension, thyroid disorders and tuberculosis struggle with medication adherence and consistent health monitoring. Patients frequently forget doses, discontinue medication, run out of medicines or experience symptoms that go unreported until their next doctor visit. These challenges are particularly significant for elderly people living alone, while their children or caregivers may live in different cities and remain unaware of their health concerns.

**Who has it, where and how often:** Elderly patients, people undergoing long-term treatment and individuals with limited digital literacy face these challenges daily, especially in rural and semi-urban India. Caregivers struggle to monitor medication routines remotely, while doctors often lack a reliable history of medication adherence and symptoms between appointments.

**The voice-first product:** Anvaya is a multilingual AI-powered voice companion that proactively calls patients at scheduled intervals and engages them in short, natural conversations in their preferred language. It verifies medication intake, records symptoms, asks adaptive follow-up questions and tracks reasons behind missed doses, such as forgetfulness, side effects or medicine unavailability. Patients can also call Anvaya anytime to report concerns. It maintains a structured health diary, detects recurring symptom patterns, predicts medicine stock shortages and sends configurable updates and priority alerts to multiple caregivers. Patients who miss calls are contacted again, with further escalation when necessary. Before medical appointments, Anvaya generates a concise doctor-ready report containing adherence history, symptom trends and patient concerns. Caregivers can configure verified medication schedules and update instructions after medical consultations. It also tracks basic well-being indicators such as sleep, appetite and energy.

**Why voice comes first:** Anvaya is designed for patients who should not need smartphones, applications, keyboards or digital literacy to manage their health. A simple phone call in their mother tongue makes continuous health monitoring accessible, even through basic feature phones. Natural conversations capture information that conventional reminder applications miss. Anvaya never diagnoses or changes prescriptions; it records, identifies concerning patterns and escalates them to caregivers or medical professionals through predefined safety protocols. Its goal is to make long-term treatment monitoring continuous, accessible and connected. Build Anvaya, a voice-first web app that calls patients on long-term treatment (diabetes, hypertension, thyroid, TB), checks their medicines, records symptoms and alerts caregivers. For the MVP, simulate phone calls in the browser.

## 1. Users, languages and accents
- Patients: aged 60+, often living alone in rural or semi-urban India, low digital literacy. They only speak; they never type.
- Languages: Hindi, Marathi, Tamil and English. Expect regional accents (Bhojpuri- or Rajasthani-tinged Hindi, Tamil-accented English), Hinglish, slow or soft speech and dentures.
- Caregivers: adult children elsewhere who set schedules and get alerts on a web dashboard.
- Doctors: read a one-page report before appointments.

## 2. The voice flow, step by step
Anvaya always speaks in the patient's set language, one question at a time, in short sentences. The call screen shows each line in large text.
1. Greeting. Anvaya: "Namaste Sharma ji, main Anvaya. Subah ki dawai ka samay ho gaya. Do minute baat karein?" Patient: "Haan bolo." If the patient says "baad mein", Anvaya retries in 30 minutes.
2. Medicine check, per medicine. Anvaya: "Metformin, safed gol goli, le li?" Patient: "Haan le li" (taken), "abhi leta hoon" (pending, ask again in 20 minutes), "ek hi li" (partial).
3. Missed dose. Anvaya: "Koi baat nahi. Kyun reh gayi?" Patient: "Chakkar aata hai isse." Anvaya classifies the reason (forgot, side effect, ran out, felt fine, other); for a side effect it asks "Kab se?" and records it.
4. Well-being. Anvaya: "Neend kaisi aayi? Bhookh theek hai?" It asks one follow-up only when the answer is not "theek".
5. Stock. When fewer than 5 days of pills remain: "Metformin ki kitni goliyan bachi hain?" Patient: "Das." Anvaya: "Das goliyan. Sahi?" It updates stock and tells the caregiver.
6. Close. Anvaya: "Aaj Metformin li, BP wali nahi li, chakkar ki wajah se. Theek hai?" After a yes: "Agli baat shaam 8 baje."
7. Patient-initiated call. A "Call Anvaya" button; the patient describes any concern, which is recorded and red-flag checked.
8. Red flags. Chest pain, breathlessness, fainting, confusion, blood in cough, or a spoken sugar/BP reading outside caregiver-set limits. Anvaya: "Yeh zaroori hai. Main abhi aapke bete ko bata rahi hoon. Takleef badhe toh 108 par call karein." This triggers an instant priority alert. Anvaya never diagnoses, changes doses or says a symptom is fine.

## 3. When things go wrong
- Low confidence (below 0.6) on speech or meaning: re-ask once, simpler: "Sirf haan ya na boliye, dawai li?" Still unclear: save "unclear", flag for the caregiver, never guess.
- Medicine name misheard ("metphormin", "sugar wali"): fuzzy-match against that patient's own list by brand, generic name, colour and purpose; confirm before saving.
- Numbers: always repeat back ("Ek sau chaalees, sahi?").
- Correction ("nahi nahi, shaam wali nahi li"): overwrite the earlier answer and read it back.
- Barge-in: stop speaking the moment the patient talks.
- 8 seconds of silence: "Aap sun rahe hain?" A second silence: end politely and schedule a retry.
- Background noise or TV: "Thoda phone ke paas aaiye." Apply noise suppression.
- Mixed language: understand any mix, reply only in the set language.
- Off-topic: one kind sentence, then return to the checklist.
- No answer: retry at +15 and +30 minutes; after 3 misses, alert caregivers.
- STT or LLM failure: switch to a fixed scripted question tree with yes/no prompts.

## 4. Build details
- Stack (superseded — see design doc): React + Tailwind frontend, Supabase (Postgres, auth), browser microphone, Sarvam AI speech-to-text and text-to-speech, an LLM that returns strict JSON per answer: {intent, medicine_id, status, reason, symptoms[], value, confidence}.
- Screens:
  a) Call screen: full screen, large text of Anvaya's current line, live transcript, a mic indicator, a big red "End call" button.
  b) Caregiver dashboard: patient cards with today's status per medicine (taken / missed / unclear / pending), missed-dose reasons, a 14-day symptom timeline, stock forecast ("Metformin runs out in 4 days"), an alerts inbox with priority badges, and a schedule and medicine editor.
  c) Doctor report: printable page with 30-day adherence % per medicine, reasons for missed doses, symptom trends, red-flag events and the patient's concerns quoted in translation.
- Tables: patients, caregivers, medicines (name, look, dose, times, stock), calls (audio, transcript, outcome), dose_events, symptoms, alerts.
- Seed data: two patients (one Hindi, one Tamil), three medicines each, a week of calls including a side-effect miss, a low-stock warning and one red-flag alert.

## Impact, success measures and risk

**Who benefits:** Patients on lifelong medicine and families worrying from afar. ICMR (Lancet Diabetes & Endocrinology): ~315M Indians with hypertension, ~101M with diabetes. Reported non-adherence in India: 25–85%. First users: elderly patients in semi-urban/rural India living alone or with children in other cities. Year-one goal: 1,000 patients via two partner clinics; then district NCD clinics and pharmacy chains.

**What changes:** Short call twice a day in the patient's language; missed doses noticed same day with reason; stock-outs predicted days ahead; caregivers informed by evening; doctor sees a 30-day record.

**Success:** Main signal — share of scheduled doses confirmed taken (4 weeks baseline, 12 weeks with Anvaya, target +20 pp). Supporting: ≥70% scheduled calls completed; 90% priority alerts acked within 2 h; zero unwarned stock-outs; ≥60% pilot doctors using the report. Later: fasting sugar and BP at follow-ups.

**Main risk:** False "haan, le li" self-reports or disengagement. Mitigation: ask per medicine by name and look; cross-check pill counts against reported doses; keep calls under two minutes; validate against clinic readings in the pilot.
