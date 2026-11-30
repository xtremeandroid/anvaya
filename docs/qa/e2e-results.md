# Anvaya — E2E QA Results

Run: 30 Nov 2026, stack via `docker compose up` (Postgres, FastAPI, Next.js), providers live:
`{"stt":["sarvam","gemini"],"tts":"sarvam","nlu":"gemini"}` (Sarvam saaras:v3 / bulbul:v3, Gemini 3.1 Flash-Lite with fallbacks).

| Suite | Result | Command |
|---|---|---|
| Backend unit + engine | **80 / 80 passed** | `cd backend && .venv/bin/pytest -q` |
| API scenarios (live providers) | **20 / 20 passed** (4 min 48 s) | `cd e2e && ../backend/.venv/bin/pytest -q api` |
| Browser E2E (Playwright, fake mic speaking macOS Lekha/Vani recordings) | **7 / 7 passed** | `cd e2e && ANVAYA_BROWSER=<chromium path> npx playwright test` |

Browser cases: B1 landing · B2 caregiver rings → patient accepts → 4 spoken Hindi turns through the real
mic→VAD→WAV→Sarvam→Gemini→engine→Sarvam voice pipeline → "Kab se?" → End call → dashboard shows the
side-effect miss · B3 Tamil "மூச்சு வாங்குது" → 108 safety line → urgent alert on dashboard · B4 8 s silence →
"Aap sun rahe hain?" · B5 inbound Hindi concern recorded · B6 editor saves · B7 report renders + A4 PDF.
Screenshots: `e2e/screens/`.

## Defects found during QA and fixed
| # | Found by | Defect | Fix / test |
|---|---|---|---|
| 1 | Code review | Medicine mentions ("sugar wali ek goli", "blood pressure ki goli") raised false red flags and ended the call | readings must follow sugar/BP and be plausible; red-flag phrases tightened — `test_medicine_mentions_are_not_red_flags` |
| 2 | Code review | Barge-in with browser voice could freeze listening forever | single-settle `play()`; barge-in only for server audio |
| 3 | Code review | Correction not persisted across requests → wrong close read-back | deep-copy + `flag_modified` — `test_correction_persists_across_requests` |
| 4 | Code review | LLM omitting `confidence` turned every answer "unclear" | borrow keyword confidence — `test_missing_confidence_uses_keyword_confidence` |
| 5 | Code review | Container clock in UTC mislabelled morning/evening | IST clock — `test_clock_is_ist` |
| 6 | Code review | Slow STT/LLM blocked dashboard polling; stale call loops after hang-up | sync handler in threadpool; per-call generation guard |
| 7 | Live run | Gemini 2.5 retired / 3.8 overloaded (503/504) | default `gemini-3.1-flash-lite` + automatic model fallback |
| 8 | Live run | Keyword fallback missed "sir ghoomta hai" as a side effect → call desynced | any bodily complaint = side effect — `test_any_known_symptom_means_side_effect` |
| 9 | Live run | No Gemini TTS model on AI Studio keys | Sarvam bulbul:v3 voice; TTS cache warmed at startup |

## Known limitations / not automated
- Barge-in feel, real accents, dentures, real room noise: manual (checklist in the plan).
- Sarvam romanization of synthetic voices can be odd ("le li" → "Lily"); Gemini still classifies correctly.
- Per-turn latency ≈ 2–5 s (Gemini + Sarvam); template lines are pre-cached.
- Symptom names from the LLM can vary ("poor_sleep" vs "insomnia") and appear as separate trend rows.
- Reset demo data before recording: `docker compose down -v && docker compose up -d`.
