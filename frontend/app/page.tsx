"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getPatients, getProviders, LANG_NAME, type Patient, type Providers } from "@/lib/api";

export default function Home() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [prov, setProv] = useState<Providers | null>(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    getPatients().then(setPatients).catch(() => setErr(true));
    getProviders().then(setProv).catch(() => {});
  }, []);

  return (
    <main className="mx-auto max-w-4xl px-4 py-10">
      <div className="flex items-baseline gap-3">
        <h1 className="text-4xl font-bold tracking-tight text-teal-900">Anvaya</h1>
        <span className="text-stone-500">अन्वय · a voice companion for long-term treatment</span>
      </div>
      <p className="mt-3 max-w-2xl text-lg text-stone-700">
        Anvaya calls elderly patients in their own language, checks each medicine by name and look, records why doses
        were missed, symptoms and stock, and tells their family the same day. Patients only speak — no app, no typing.
      </p>
      {prov && (
        <p className="mt-3 text-sm text-stone-500">
          Listening: <b>{prov.stt.length ? prov.stt.map((s) => (s === "wispr" ? "Wispr Flow" : "Gemini")).join(" → ") : "browser"}</b>
          {" · "}Voice: <b>{prov.tts === "gemini" ? "Gemini TTS" : "browser"}</b>
          {" · "}Understanding: <b>{prov.nlu === "gemini" ? "Gemini" : "keywords"}</b>
        </p>
      )}
      {err && <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-800">Can't reach the Anvaya API. Is the backend running on port 8000?</p>}

      <h2 className="mt-10 text-sm font-semibold uppercase tracking-wider text-stone-500">Patient phones (simulated)</h2>
      <div className="mt-3 grid gap-4 sm:grid-cols-2">
        {patients.map((p) => (
          <Link key={p.id} href={`/call/${p.id}`}
            className="group rounded-3xl border-2 border-stone-200 bg-white p-6 shadow-sm transition hover:border-teal-600">
            <div className="text-2xl font-semibold">📱 {p.name}</div>
            <div className="mt-1 text-stone-600">{p.age} · {p.city} · speaks {LANG_NAME[p.language]}</div>
            <div className="mt-1 text-sm text-stone-500">{p.conditions.join(", ")}</div>
            <div className="mt-4 text-teal-700 group-hover:underline">Open phone →</div>
          </Link>
        ))}
      </div>

      <h2 className="mt-10 text-sm font-semibold uppercase tracking-wider text-stone-500">Family & doctor</h2>
      <div className="mt-3 grid gap-4 sm:grid-cols-2">
        <Link href="/dashboard" className="rounded-3xl border-2 border-stone-200 bg-white p-6 shadow-sm hover:border-teal-600">
          <div className="text-2xl font-semibold">👨‍👩‍👧 Caregiver dashboard</div>
          <div className="mt-1 text-stone-600">Today's doses, alerts, stock, symptoms, schedule editor</div>
        </Link>
        {patients[0] && (
          <Link href={`/report/${patients[0].id}`} className="rounded-3xl border-2 border-stone-200 bg-white p-6 shadow-sm hover:border-teal-600">
            <div className="text-2xl font-semibold">🩺 Doctor report</div>
            <div className="mt-1 text-stone-600">One printable page before the appointment</div>
          </Link>
        )}
      </div>
      <p className="mt-10 text-sm text-stone-500">Tip: use Chrome and allow microphone access. Headphones avoid Anvaya hearing herself.</p>
    </main>
  );
}
