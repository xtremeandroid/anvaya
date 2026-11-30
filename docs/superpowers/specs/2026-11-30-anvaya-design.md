# Anvaya — Design (Hackathon Prototype)

Date: 2026-11-30 · Deadline: submissions close 23:59 IST today.

## 1. Intent and why

Anvaya is a voice-first companion that "calls" elderly patients on long-term treatment
(diabetes, hypertension, thyroid, TB), checks each medicine by name and look, records
missed-dose reasons, symptoms, well-being and stock, and alerts caregivers. Doctors get a
one-page pre-visit report. Patients only speak; they never type.

This build is a **working prototype for the Scaler × Wispr Flow hackathon (Round 2)**.
Required deliverables: public repo where `docker compose up` starts the app (env vars and
keys listed in README), a YouTube walkthrough of the core flow, an idea deck. The hackathon
is Wispr's ("Build for the way India talks"), so **Wispr Flow's speech-to-text API is the
primary STT** and its use must be visible in code, README and video.

The full product spec (voice flow steps 1–8, failure handling, screens, tables, seed data)
is the user's original brief, saved at `docs/brief.md`, and is the source of truth for behaviour; this document records
how we build it and what we cut. Where this doc is silent, follow the brief.

## 2. Goals, non-goals, anti-goals

**Goals (must show in the video)**
- A browser-simulated call in Hindi (primary demo) and Tamil, running the brief's flow:
  greeting → per-medicine check (name + look) → missed-dose reason → well-being → stock
  (when < 5 days left) → read-back close. Large text of Anvaya's line, live transcript,
  mic indicator, big red End call.
- Patient-initiated "Call Anvaya" with red-flag detection and an instant priority alert.
- Safety rules: low-confidence re-ask then "unclear" (never guess), number read-back,
  corrections overwrite + read back, fuzzy medicine-name match with confirmation,
  barge-in, silence handling, never diagnose/change doses/say a symptom is fine.
- Caregiver dashboard and printable doctor report populated from seed + live call data.
- `docker compose up` works **with zero API keys** (degraded mode, see §5), and fully with keys.

**Non-goals (cut for today)**
- Real telephony, real scheduled outbound dialling, SMS/WhatsApp delivery of alerts.
- Real auth/multi-tenant accounts. Demo has a fixed caregiver ("Rohan Sharma") and
  a role switcher; no login. (My call — saves ~1h; spec's auth is a production item.)
- Streaming STT / true full-duplex audio. Turn-based is enough.
- Marathi and English are supported by config and prompts but only Hindi and Tamil are
  seeded and demo-tested.

**Anti-goals (would be failure even if it "works")**
- Anvaya saying anything diagnostic, reassuring about a symptom, or suggesting dose changes.
- Guessing a dose status when unsure (must save `unclear`).
- A demo that breaks live: unpredictable LLM-driven dialogue, long silent waits.
- Judges unable to run it because a key or cloud service is missing.

## 3. Constraints

- ~11 hours total including video and deck → build budget ~6–7 hours.
- Docker Compose, three services, no external DB.
- Wispr API: approval-gated (user is obtaining a key today). STT only. REST
  `POST https://platform-api.wisprflow.ai/api/v1/dash/api`, `Authorization: Bearer <key>`,
  body `audio` = base64 16 kHz mono PCM WAV, `language` (ISO 639-1; docs ambiguous whether
  top-level array or inside `properties` — test both), `context.dictionary_context` (word
  list), `context.conversation`. Response `{text, detected_language, ...}`. Tamil/Marathi
  need explicit language; codes unverified — test on first key.
- **No Sarvam key available.** Google Gemini API key (free, from Google AI Studio) covers
  LLM (answer classification + translation), TTS (Gemini TTS model; supports hi/ta/mr/en) and
  fallback STT (Gemini audio understanding). Verify current model names and free-tier limits
  at build time. Sarvam removed from the stack.

## 4. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| A | **Deterministic call script (state machine) in the backend; LLM only classifies each answer into strict JSON** | Predictable, safe, every rule is plain code; slightly less "natural" | **Chosen** |
| B | LLM drives the whole conversation with tools | More natural; can skip medicines or say "it's fine"; risky on video | Rejected |
| C | Real-time streaming voice | Lower latency, true barge-in; plumbing would eat the build | Rejected |

Stack decisions (user's): **Next.js** frontend (UI only), **FastAPI** backend (all logic,
Python chosen for add-ons), **Postgres**, Docker Compose. Supabase and NestJS were dropped.
STT: **Wispr primary** (user's). **Gemini** for LLM, TTS and fallback STT (user has a Gemini key; Sarvam dropped).

## 5. Architecture

```
browser (Next.js :3000)                     FastAPI (:8000)                 Postgres (:5432)
 call screen ── WAV turn (16k mono) ──▶  /calls/{id}/turn
   mic + VAD + barge-in                     STT chain: Wispr → Gemini → browser
   plays TTS audio  ◀── {line, audio, ...}  NLU: LLM JSON → keyword fallback
 dashboard / report ── REST JSON ──────▶   CallEngine (state machine)  ──▶ tables
                                            TTS: Gemini TTS → browser speechSynthesis
```

**Turn loop.** Backend returns Anvaya's next line (text + TTS audio base64 or null). Browser
plays it, then listens. Browser-side VAD (WebAudio RMS threshold) detects speech start/end
(end = ~1.2 s below threshold). On end, it encodes 16 kHz mono WAV and POSTs to `/turn`.
Barge-in: while TTS plays, mic stays open; speech above threshold for >250 ms stops
playback and starts recording. Mic via `getUserMedia` with `noiseSuppression`,
`echoCancellation`, `autoGainControl` on.

**Degradation chain (zero-key mode works end to end):**
- STT: Wispr → Gemini audio transcription → browser Web Speech API (`SpeechRecognition` with `hi-IN`/`ta-IN`,
  Chrome) — when the backend reports no server STT, the browser transcribes locally and posts
  text instead of audio.
- TTS: Gemini TTS → browser `speechSynthesis` (backend returns `audio: null`).
- NLU: LLM → deterministic keyword classifier per language (haan/ha/le li/aamaa/seri…,
  nahi/illai…, reason keywords, red-flag keywords, number words). In this mode the engine
  uses the brief's scripted yes/no question tree.
- A provider badge on the call screen shows which engines are live ("STT: Wispr Flow").

## 6. Backend (FastAPI)

**NLU contract** — every answer → `{intent, medicine_id, status, reason, symptoms[], value,
confidence}` validated with Pydantic; invalid JSON = treat as confidence 0.
- `intent`: `yes | no | later | taken | not_taken | partial | pending | reason | wellbeing |
  number | correction | concern | off_topic | unclear`
- `status`: `taken | missed | partial | pending | unclear`
- `reason`: `forgot | side_effect | ran_out | felt_fine | other`
The prompt includes: current question/step, the patient's medicine list (brand, generic,
look, purpose), set language, and the instruction to return JSON only. Red-flag detection
runs on **every** turn as keywords (multilingual list) **and** LLM symptom output; either hit
triggers the red-flag path. Readings (sugar/BP) compared to caregiver limits in code.

**LLM provider:** Google Gemini (Flash-class model) via `google-genai` SDK with JSON
response schema enforcement. Model name configurable by env. TTS responses are PCM; backend
wraps them as WAV for the browser. Cache TTS audio per (language, line text) on disk — most
lines are templates, so this saves free-tier quota and latency.

**CallEngine** — explicit steps, persisted per call so a refresh resumes:
`greeting → med[i] (→ reason → since_when if side_effect) → wellbeing(sleep, appetite,
energy; one follow-up only if not "theek") → stock[i] (only meds with <5 days; number →
read-back → confirm) → close (read-back summary → confirm → "next call at …") → end`.
Patient-initiated calls: `greeting_inbound → concern (record, red-flag check, ask "aur kuch?")
→ close`. Cross-cutting handlers on any step: red flag (speak fixed safety line, create
priority alert, continue or end), correction (find target med/answer, overwrite, read back),
low confidence (one simpler re-ask, then save `unclear` + caregiver flag), silence (browser
sends `silence` event; first → "Aap sun rahe hain?", second → end + schedule retry),
"later" (end + retry +30 min), noise (browser sends `noisy` when sustained RMS with no
recognizable speech → "Thoda phone ke paas aaiye"), off-topic (one kind fixed line, re-ask).
All Anvaya lines come from **per-language templates** (hi, ta, mr, en), not LLM generation —
keeps language consistent and safe. Fuzzy med match: rapidfuzz over brand/generic/
colour/purpose aliases per patient, confirm before saving.

**Scheduling/retries (simulated):** a `scheduled_calls` concept on the `calls` table
(status `scheduled|ringing|completed|missed|retry`). Dashboard has "Ring now" per patient;
patient screen shows an incoming-call ring (Accept / ignore). Ignored or silent → retry
records at +15/+30 (shown in dashboard); after 3 misses → caregiver alert. Instead of a
simulated clock, each pending retry has a "Retry now" button (my call — avoids a shared fake
clock touching every date calculation). No background cron.

**Stock:** `days_left = stock / doses_per_day`; decremented on each `taken` event;
updated on patient count. Forecast "runs out in N days". Pill-count cross-check: flag when
reported count differs from expected by more than 2 (supports the "self-report" risk story).

**API (indicative):** `POST /calls` (start outbound/inbound), `POST /calls/{id}/turn`
(audio or text or event), `POST /calls/{id}/end`, `GET /patients`, `GET /patients/{id}/today`,
`GET /patients/{id}/timeline?days=14`, `GET /patients/{id}/report?days=30`,
`GET/POST/PATCH /patients/{id}/medicines`, `GET /alerts`, `POST /alerts/{id}/ack`,
`GET /health/providers`.

**Data model:** brief's tables — `patients` (name, honorific, language, phone, city,
condition list, call times, reading limits), `caregivers` (name, relation, patient link,
alert prefs), `medicines` (brand, generic, look, purpose, dose, times[], stock, aliases[]),
`calls` (patient, direction, status, scheduled_at, started/ended, transcript JSON, audio
path, outcome, attempt), `dose_events` (medicine, date, slot, status, reason, note, source
call), `symptoms` (name, since, severity text, quote original + translation, call),
`alerts` (priority `red|high|normal`, type, message, created, acknowledged_at). Audio saved
to a Docker volume; path in `calls`.

**Seed:** two patients — Kamla Sharma (Hindi, Indore; caregiver son Rohan in Pune;
Metformin, Amlodipine, Thyroxine) and Lakshmi Iyer (Tamil, Madurai; caregiver daughter in
Bengaluru; Metformin, Telmisartan, Atorvastatin). 30 days of dose events (needed for the
30-day report) with ~a week of call transcripts, including a side-effect miss (Amlodipine,
dizziness), a low-stock warning, and one red-flag alert (breathlessness). Loaded idempotently
on backend startup.

## 7. Frontend (Next.js + Tailwind)

- `/` — landing: pick patient phone simulator or caregiver dashboard.
- `/call/[patientId]` — full-screen phone UI. Idle state shows big "Call Anvaya" and an
  incoming-ring overlay when the caregiver triggers a call. In call: Anvaya's current line in
  very large text (with translation in small text beneath for judges), live transcript list,
  pulsing mic indicator (listening / speaking / thinking), provider badge, big red End call.
- `/dashboard` — patient cards: today's status per medicine (taken/missed/unclear/pending
  colour badges), missed-dose reasons, stock forecast, 14-day symptom timeline (simple grid),
  alerts inbox with priority badges + acknowledge, "Ring now", schedule & medicine editor
  (form: name, look, dose, times, stock, limits).
- `/report/[patientId]` — printable A4 (print CSS): 30-day adherence % per medicine, missed
  reasons breakdown, symptom trends, red-flag events, patient concerns quoted (original +
  English translation).
- Dashboard polls every 5 s so a red-flag alert appears live in the video (split screen).

## 8. Repo & delivery

- `docker-compose.yml`: `db` (postgres:16), `api` (FastAPI, uvicorn, runs migrations+seed
  on start), `web` (Next.js production build). `.env.example` with `WISPR_API_KEY`,
  `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TTS_MODEL` — all optional.
- README: what it is, run steps, env vars, which providers activate with which keys, demo script.
- Browser mic requires `localhost` or HTTPS — fine for `docker compose up` locally.

## 9. Suggested time budget

Backend core + seed ~2h · call screen + audio/VAD ~1.5h · providers (Wispr/Sarvam/LLM)
~1h · dashboard + report ~1.5h · Docker/README ~0.5h · then video + deck. Order of build
favours the Hindi happy path end-to-end first, then failure handlers, then screens.

## 10. Calls made after builder review (marked as my calls)

- **Which doses a call covers:** one call = one slot (morning or evening). It asks about each
  medicine due in that slot. `dose_events` keyed by (medicine, date, slot). Corrections may
  target the other slot of the same day ("shaam wali nahi li"). Adherence % = taken / scheduled
  slot-doses; partial counts as 0.5. Stock decrements per taken dose.
- **Pill look:** Anvaya describes it ("Metformin, safed gol goli, le li?") and the patient
  answers yes/no — per the brief. Fuzzy matching applies only when the patient names a
  medicine themselves (corrections, concerns).
- **After a red flag:** Anvaya speaks the fixed safety line, creates a `red` alert, and
  **ends the call** (no further checklist questions; remaining doses stay `pending`). Rationale:
  keep the patient free to call 108 / family; never keep someone with chest pain on a checklist.
  Red-flag list = the brief's (chest pain, breathlessness, fainting, confusion, blood in cough,
  out-of-limit sugar/BP readings).
- **Translations:** Anvaya's template lines carry pre-written English. Patient speech is
  translated by the LLM when available (stored as `quote_en`); in zero-key mode it is stored
  untranslated and the report shows the original with "(translation unavailable)". Seed quotes
  have English.
- **Build order:** build and test the full flow on Gemini/browser speech first; the Wispr
  provider is a thin module wired in early behind `WISPR_API_KEY` and verified as soon as the
  key arrives (test `language` shape and `hi`/`ta` codes). Video records with Wispr active.
  If the key never arrives, README and video show the provider code and the fallback badge.

## 11. Left to the builder

Exact VAD thresholds, prompt wording, keyword lists, UI styling details, ORM choice
(SQLAlchemy recommended), template phrasing in Tamil/Marathi (keep short, polite, natural),
how the Wispr `language` field is shaped once tested.
