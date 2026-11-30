"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  acceptCall, declineCall, endCall, getIncoming, getPatient, getProviders, LANG_NAME, sendTurn, startCall,
  type Patient, type Providers, type Turn,
} from "@/lib/api";
import { VoiceIO } from "@/lib/audio";
import { browserSttAvailable, recognizeOnce } from "@/lib/browserSpeech";

type Phase = "idle" | "ringing" | "connecting" | "in_call" | "ended";
type Mode = "speaking" | "listening" | "thinking";
type Line = { speaker: "anvaya" | "patient"; text: string; text_en?: string | null; provider?: string | null };

const PROVIDER_NAME: Record<string, string> = { wispr: "Wispr Flow", gemini: "Gemini", browser: "Browser" };

export default function CallPage({ params }: { params: { id: string } }) {
  const pid = Number(params.id);
  const [patient, setPatient] = useState<Patient | null>(null);
  const [prov, setProv] = useState<Providers | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [mode, setMode] = useState<Mode>("thinking");
  const [current, setCurrent] = useState<Turn | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [incoming, setIncoming] = useState<{ id: number; slot: string } | null>(null);
  const [level, setLevel] = useState(0);
  const [lastStt, setLastStt] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const voice = useRef<VoiceIO | null>(null);
  const active = useRef(false);
  const gen = useRef(0); // each call gets a generation; stale loops exit
  const callId = useRef<number | null>(null);
  const serverStt = useRef(true);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getPatient(pid).then(setPatient).catch(() => setError("Patient not found"));
    getProviders().then((p) => { setProv(p); serverStt.current = p.stt.length > 0; }).catch(() => {});
  }, [pid]);

  // Poll for an incoming (caregiver-triggered or scheduled) call while idle.
  useEffect(() => {
    if (phase !== "idle" && phase !== "ended") return;
    const t = setInterval(() => {
      getIncoming(pid).then((c) => { if (c) { setIncoming(c); setPhase("ringing"); } }).catch(() => {});
    }, 3000);
    return () => clearInterval(t);
  }, [phase, pid]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [lines]);
  useEffect(() => () => { active.current = false; voice.current?.close(); }, []);

  const ensureVoice = async () => {
    if (!voice.current) {
      const v = new VoiceIO();
      await v.init();
      v.onLevel(setLevel);
      voice.current = v;
    }
    return voice.current;
  };

  const loop = useCallback(async (first: Turn) => {
    const v = voice.current!;
    const myGen = gen.current;
    const alive = () => active.current && gen.current === myGen;
    const lang = first.language;
    let turn: Turn = first;
    while (alive()) {
      setCurrent(turn);
      setLines((l) => [...l, { speaker: "anvaya", text: turn.line, text_en: turn.line_en, provider: turn.tts_provider }]);
      setMode("speaking");
      const { bargedIn } = await v.play(turn.audio_b64, turn.line, lang);
      if (!alive()) return;
      if (turn.ended) { setPhase("ended"); active.current = false; return; }
      setMode("listening");
      let next: Turn | null = null;
      try {
        if (serverStt.current) {
          const r = await v.listen();
          if (!alive()) return;
          setMode("thinking");
          if (r.kind === "speech") {
            try {
              next = await sendTurn(callId.current!, { audio: r.wav });
            } catch (e: any) {
              if (e?.status === 424 && browserSttAvailable()) serverStt.current = false; // re-listen with browser STT
              else throw e;
            }
          } else {
            next = await sendTurn(callId.current!, { event: r.kind });
          }
        }
        if (!next && !serverStt.current) {
          if (bargedIn) v.cancelListen();
          setMode("listening");
          const r = await recognizeOnce(lang);
          if (!alive()) return;
          setMode("thinking");
          next = r.kind === "speech"
            ? await sendTurn(callId.current!, { text: r.text, sttProvider: "browser" })
            : await sendTurn(callId.current!, { event: "silence" });
        }
      } catch (e) {
        if (!alive()) return;
        setError("Connection problem — please try again.");
        active.current = false;
        setPhase("ended");
        return;
      }
      if (!next) continue;
      if (next.patient_text !== null && next.patient_text !== undefined) {
        setLines((l) => [...l, { speaker: "patient", text: next!.patient_text || "…", provider: next!.stt_provider }]);
        setLastStt(next.stt_provider);
      }
      turn = next;
    }
  }, []);

  const begin = async (fn: () => Promise<{ call_id: number; turn: Turn }>) => {
    setError(null);
    setLines([]);
    setPhase("connecting");
    try {
      await ensureVoice();
    } catch {
      setError("Microphone permission is needed for the call.");
      setPhase("idle");
      return;
    }
    try {
      const { call_id, turn } = await fn();
      callId.current = call_id;
      gen.current += 1;
      active.current = true;
      setPhase("in_call");
      loop(turn);
    } catch {
      setError("Couldn't connect the call.");
      setPhase("idle");
    }
  };

  const hangUp = async () => {
    active.current = false;
    gen.current += 1;
    voice.current?.stopPlayback();
    voice.current?.cancelListen();
    if (callId.current) await endCall(callId.current).catch(() => {});
    setPhase("ended");
  };

  const lang = patient?.language || "hi";
  const sttLabel = lastStt ? PROVIDER_NAME[lastStt] : prov?.stt.length ? PROVIDER_NAME[prov.stt[0]] : "Browser";

  return (
    <main className="flex min-h-screen flex-col bg-stone-950 text-white">
      <header className="no-print flex items-center justify-between px-5 py-3 text-sm text-stone-400">
        <Link href="/" className="hover:text-white">← Anvaya</Link>
        <span>{patient ? `${patient.name}'s phone · ${patient.city} · ${LANG_NAME[lang]}` : ""}</span>
        <span className="flex gap-2">
          <span className="rounded-full bg-stone-800 px-2 py-0.5">Listening: {sttLabel}</span>
          <span className="rounded-full bg-stone-800 px-2 py-0.5">Voice: {prov?.tts === "gemini" ? "Gemini" : "Browser"}</span>
        </span>
      </header>

      {error && <div className="mx-auto mt-2 rounded-lg bg-red-900/60 px-4 py-2 text-red-100">{error}</div>}

      {(phase === "idle" || phase === "ended") && (
        <section className="flex flex-1 flex-col items-center justify-center gap-8 px-6 text-center">
          {phase === "ended" && current && (
            <div className="max-w-2xl">
              <div className="text-sm uppercase tracking-widest text-stone-500">Call ended</div>
              <div className="mt-2 text-3xl leading-snug">{current.line}</div>
              <div className="mt-2 text-stone-400">{current.line_en}</div>
            </div>
          )}
          <button onClick={() => begin(() => startCall(pid, "inbound"))}
            className="flex h-56 w-56 flex-col items-center justify-center rounded-full bg-teal-600 text-3xl font-semibold shadow-2xl shadow-teal-900 transition hover:bg-teal-500 active:scale-95">
            <span className="text-6xl">📞</span>
            <span className="mt-2">Call Anvaya</span>
          </button>
          <p className="max-w-md text-stone-400">Press to talk to Anvaya any time. Anvaya will also ring this phone at medicine time.</p>
        </section>
      )}

      {phase === "ringing" && incoming && (
        <section className="flex flex-1 flex-col items-center justify-center gap-10 text-center">
          <div className="animate-pulse text-7xl">📳</div>
          <div>
            <div className="text-4xl font-semibold">Anvaya is calling…</div>
            <div className="mt-2 text-xl text-stone-400">{incoming.slot === "evening" ? "Evening" : "Morning"} medicine check</div>
          </div>
          <div className="flex gap-16">
            <button onClick={() => { declineCall(incoming.id).catch(() => {}); setIncoming(null); setPhase("idle"); }}
              className="h-28 w-28 rounded-full bg-red-600 text-5xl shadow-xl hover:bg-red-500" aria-label="Decline">✕</button>
            <button onClick={() => { const id = incoming.id; setIncoming(null); begin(() => acceptCall(id)); }}
              className="h-28 w-28 animate-bounce rounded-full bg-green-600 text-5xl shadow-xl hover:bg-green-500" aria-label="Accept">📞</button>
          </div>
        </section>
      )}

      {phase === "connecting" && (
        <section className="flex flex-1 items-center justify-center text-3xl text-stone-400">Connecting…</section>
      )}

      {phase === "in_call" && (
        <section className="flex flex-1 flex-col">
          <div className="flex flex-1 flex-col items-center justify-center px-6 text-center">
            <div className="text-sm uppercase tracking-widest text-teal-400">Anvaya</div>
            <div lang={lang} className="mt-4 max-w-4xl text-4xl font-semibold leading-tight sm:text-5xl md:text-6xl">
              {current?.line}
            </div>
            <div className="mt-4 max-w-3xl text-lg text-stone-400">{current?.line_en}</div>

            <div className="mt-10 flex flex-col items-center gap-3">
              <div className="relative flex h-24 w-24 items-center justify-center">
                <div className={`absolute inset-0 rounded-full ${mode === "listening" ? "bg-green-500/30" : mode === "speaking" ? "bg-teal-500/20" : "bg-stone-600/30"}`}
                  style={{ transform: `scale(${1 + (mode === "listening" ? level * 0.8 : 0)})`, transition: "transform 80ms" }} />
                <div className={`relative flex h-16 w-16 items-center justify-center rounded-full text-3xl ${mode === "listening" ? "bg-green-600" : mode === "speaking" ? "bg-teal-700" : "bg-stone-700"}`}>
                  {mode === "listening" ? "🎙️" : mode === "speaking" ? "🔊" : "…"}
                </div>
              </div>
              <div className="text-lg text-stone-300">
                {mode === "listening" ? "Listening — please speak" : mode === "speaking" ? "Anvaya is speaking (you can interrupt)" : "Understanding…"}
              </div>
            </div>
          </div>

          <div className="mx-auto mb-4 max-h-56 w-full max-w-3xl overflow-y-auto rounded-2xl bg-stone-900 p-4 text-left">
            {lines.map((l, i) => (
              <div key={i} className={`py-1 ${l.speaker === "anvaya" ? "text-teal-300" : "text-white"}`}>
                <span className="mr-2 text-xs uppercase text-stone-500">{l.speaker === "anvaya" ? "Anvaya" : "Patient"}</span>
                {l.text}
                {l.speaker === "patient" && l.provider && <span className="ml-2 text-xs text-stone-500">via {PROVIDER_NAME[l.provider] || l.provider}</span>}
              </div>
            ))}
            <div ref={bottom} />
          </div>

          <div className="flex justify-center pb-8">
            <button onClick={hangUp}
              className="rounded-full bg-red-600 px-16 py-6 text-3xl font-bold shadow-xl hover:bg-red-500 active:scale-95">
              End call
            </button>
          </div>
        </section>
      )}
    </main>
  );
}
