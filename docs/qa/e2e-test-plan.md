# Anvaya — End-to-End QA Plan

Scope: the full prototype as judges run it (`docker compose up`): browser call screen with real mic pipeline,
FastAPI call engine, speech/LLM providers with fallbacks, caregiver dashboard, doctor report.

## How we test

| Layer | Tool | What it proves | Command |
|---|---|---|---|
| Unit / engine | pytest (SQLite) | Call script, keyword NLU, numbers, red flags, retries, stock, report maths | `cd backend && .venv/bin/pytest -q` |
| API scenarios | pytest + httpx against the **running stack** (Postgres, real providers) | Every voice-flow branch from the brief, end to end over HTTP, with live Gemini when a key is set | `cd e2e && ../backend/.venv/bin/pytest -q api` |
| Browser E2E | Playwright (Chromium) with a **fake microphone** that plays recorded patient speech (macOS `say` voices Lekha/hi and Vani/ta) | The real browser pipeline: getUserMedia → VAD → 16 kHz WAV → server STT → engine → UI, plus dashboard/report/editor flows | `cd e2e && npx playwright test` |
| Manual | Human with headphones | Accent, soft speech, barge-in feel, real room noise, video take | checklist below |

Environment matrix: (A) **no keys** — browser STT/TTS + keyword NLU; (B) **Gemini key** — Gemini NLU + Gemini STT fallback;
(C) **Wispr + Gemini** — Wispr primary STT. API scenarios run in whichever mode the stack is in; mode A is also covered by unit tests.

## Test cases

Legend: **U** unit, **A** API scenario, **B** browser E2E, **M** manual.

### 1. Outbound call — happy path (brief §2.1–2.6)
| ID | Case | Expected | Cov |
|---|---|---|---|
| F1 | Greeting in Hindi for Kamla, morning | "Namaste Sharma ji, main Anvaya. Subah ki dawai…" | U A B |
| F2 | Per-medicine question with look | "Metformin, safed gol goli, le li?" one medicine at a time, only meds due in this slot | U A |
| F3 | Taken / pending / partial / missed answers | taken→stock −1; pending→re-check call +20 min; partial/missed→reason question | U A |
| F4 | Missed → reason → side effect → "Kab se?" | reason=side_effect, Symptom saved with quote + English, side-effect alert | U A |
| F5 | Well-being follow-up only when not "theek" | one follow-up, wellbeing symptom stored | U A |
| F6 | Stock < 5 days → count → read-back → confirm | "Das goliyan. Sahi?"; stock updated; caregiver alert | U A |
| F7 | Close read-back + next call time | "Aaj Metformin li, Amlodipine nahi li, chakkar ki wajah se. Theek hai?" → "Agli baat shaam 8 baje." | U A |
| F8 | Tamil call for Lakshmi | All lines in Tamil script, Tamil answers understood | U A |
| F9 | Dashboard reflects the call within 5 s | today's statuses, reason, stock forecast, call list | B |

### 2. Patient-initiated call (§2.7)
| ID | Case | Expected | Cov |
|---|---|---|---|
| P1 | "Call Anvaya" → concern → "nahi" | concern stored with translation, info alert, polite close | U A B |
| P2 | Concern containing a red flag | red alert, safety line, call ends | U A |

### 3. Red flags & safety (§2.8)
| ID | Case | Expected | Cov |
|---|---|---|---|
| R1 | "seene mein dard" / "saans phool rahi" / "மூச்சு வாங்குது" at any step | fixed safety line with bete/beti/மகளுக்கு + 108, red alert, call ends | U A |
| R2 | Spoken sugar 320 / BP 190 | out-of-limit reading → red alert | U A |
| R3 | Medicine mentions are not readings ("sugar wali ek goli", "BP ki dawai do baar", "blood pressure ki goli") | no red flag, call continues | U A |
| R4 | Anvaya never generates free text | all lines come from templates (code review) | U |

### 4. When things go wrong (§3)
| ID | Case | Expected | Cov |
|---|---|---|---|
| E1 | Low confidence / gibberish ("hmm") | simpler re-ask, then `unclear` + caregiver alert, move on | U A |
| E2 | Empty transcript (soft speech) | treated as low confidence, not silence | U |
| E3 | Misheard medicine ("metphormin", "sugar wali") | fuzzy match to the patient's own list | U |
| E4 | Number read-back, number correction at confirm | re-confirms the new number | U A |
| E5 | Correction "nahi nahi, metformin nahi li" | overwrites, reads back, persists to the close summary across requests | U A |
| E6 | Mixed yes/no "haan… nahi nahi, nahi li" | last statement wins → missed | U |
| E7 | 8 s silence ×1 / ×2 | "Aap sun rahe hain?" then goodbye + retry +15 | U A B |
| E8 | Noisy room | "Thoda phone ke paas aaiye." + re-ask | U A |
| E9 | "Baad mein" | goodbye, retry +30 min | U A |
| E10 | Declined/unanswered ×3 | retries +15/+30, then caregiver alert | U A |
| E11 | Gemini 503/504/invalid JSON/missing fields | next model or keyword fallback; call continues | U |
| E12 | No server STT (no keys) | API 424 → browser speech recognition | U M |
| E13 | Barge-in | playback stops when the patient talks (server audio only) | M |
| E14 | Hang up mid-turn, call again | no duplicate loops; new call clean | M |

### 5. Dashboard, editor, report
| ID | Case | Expected | Cov |
|---|---|---|---|
| D1 | Dashboard loads both patients, alerts sorted (open first, red first) | | A B |
| D2 | Acknowledge alert | moves to "seen" | A B |
| D3 | Ring now → patient phone shows incoming call → Accept | | B |
| D4 | Retry now on a scheduled retry | phone rings | A |
| D5 | Medicine editor: change stock, add medicine, save | forecast updates; new med asked in next call | A B |
| D6 | Doctor report: adherence %, reasons, trends, red flags with ack minutes, quotes original + English | renders; prints on one A4 page | A B M |

### 6. Packaging
| ID | Case | Expected | Cov |
|---|---|---|---|
| K1 | Fresh clone, `docker compose down -v && docker compose up --build` | three containers healthy, seeded, UI on :3000 | M |
| K2 | Zero keys | full call works with browser speech | M |
| K3 | Port 3000 busy | `WEB_PORT=3001` works, CORS ok | M |

## Manual checklist before recording
- [ ] Chrome, headphones, mic permission granted, quiet room
- [ ] `docker compose down -v && docker compose up --build` (fresh seed)
- [ ] `curl localhost:8000/health/providers` shows the intended providers
- [ ] Hindi happy path end to end, read-back correct
- [ ] Red flag from Lakshmi's phone appears on dashboard within 5 s
- [ ] Barge-in: talk over Anvaya; she stops
- [ ] Report prints on one page

## Results
See `docs/qa/e2e-results.md` (filled in by the run).
