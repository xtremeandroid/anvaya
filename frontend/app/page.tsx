"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getPatients, getProviders, LANG_NAME, type Patient, type Providers } from "@/lib/api";
import Icon from "@/components/Icon";

export default function Home() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [prov, setProv] = useState<Providers | null>(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    getPatients().then(setPatients).catch(() => setErr(true));
    getProviders().then(setProv).catch(() => {});
  }, []);

  return (
    <main className="mx-auto max-w-3xl px-5 pb-16 pt-12 sm:pt-20">
      <div className="flex items-center gap-2.5">
        <span className="grid h-7 w-7 place-items-center rounded-lg bg-zinc-900 text-[13px] font-semibold text-white">A</span>
        <span className="text-[15px] font-semibold tracking-tight">Anvaya</span>
        <span className="text-sm text-zinc-400">अन्वय</span>
      </div>

      <h1 className="mt-10 max-w-2xl text-[34px] font-semibold leading-[1.15] tracking-tight text-zinc-900 sm:text-[40px]">
        A daily phone call that keeps long-term treatment on track.
      </h1>
      <p className="mt-4 max-w-2xl text-[17px] leading-relaxed text-zinc-600">
        Anvaya calls elderly patients in their own language, checks each medicine by name and look, records why doses
        were missed, symptoms and stock, and tells their family the same day. Patients only speak — no app, no typing.
      </p>
      {prov && (
        <dl className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-[13px]">
          <div className="flex items-center gap-2"><dt className="text-zinc-500">Listening</dt>
            <dd className="font-medium text-zinc-800">{prov.stt.length ? prov.stt.map((s) => (s === "sarvam" ? "Sarvam AI" : "Gemini")).join(" → ") : "browser"}</dd></div>
          <div className="flex items-center gap-2"><dt className="text-zinc-500">Voice</dt>
            <dd className="font-medium text-zinc-800">{prov.tts === "sarvam" ? "Sarvam AI" : prov.tts === "gemini" ? "Gemini TTS" : "browser"}</dd></div>
          <div className="flex items-center gap-2"><dt className="text-zinc-500">Understanding</dt>
            <dd className="font-medium text-zinc-800">{prov.nlu === "gemini" ? "Gemini" : "keywords"}</dd></div>
        </dl>
      )}
      {err && (
        <p className="mt-8 flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <Icon name="alert" size={16} className="mt-0.5" />
          Can't reach the Anvaya API. Is the backend running on port 8000?
        </p>
      )}

      <h2 className="label mt-14">Patient phones (simulated)</h2>
      <div className="card mt-3 divide-y divide-zinc-100 overflow-hidden">
        {patients.map((p) => (
          <Link key={p.id} href={`/call/${p.id}`}
            className="group flex items-center gap-4 px-5 py-4 transition-colors hover:bg-zinc-50">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-zinc-100 text-sm font-medium text-zinc-600">
              {p.name.split(" ").map((w) => w[0]).slice(0, 2).join("")}
            </span>
            <div className="min-w-0 flex-1">
              <div className="font-medium text-zinc-900">{p.name}</div>
              <div className="truncate text-[13px] text-zinc-500">
                <span className="tabular-nums">{p.age}</span> · {p.city} · speaks {LANG_NAME[p.language]} · {p.conditions.join(", ")}
              </div>
            </div>
            <span className="flex items-center gap-1.5 text-[13px] font-medium text-zinc-500 group-hover:text-accent">
              <Icon name="phone" size={15} /> Open phone
            </span>
          </Link>
        ))}
        {patients.length === 0 && !err && <div className="px-5 py-4 text-sm text-zinc-400">Loading…</div>}
      </div>

      <h2 className="label mt-10">Family & doctor</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <Link href="/dashboard" className="card group p-5 transition-colors hover:border-zinc-300">
          <Icon name="users" size={20} className="text-zinc-400 group-hover:text-accent" />
          <div className="mt-4 flex items-center gap-1.5 font-medium text-zinc-900">Caregiver dashboard</div>
          <div className="mt-1 text-[13px] text-zinc-500">Today's doses, alerts, stock, symptoms, schedule editor</div>
        </Link>
        {patients[0] && (
          <Link href={`/report/${patients[0].id}`} className="card group p-5 transition-colors hover:border-zinc-300">
            <Icon name="file" size={20} className="text-zinc-400 group-hover:text-accent" />
            <div className="mt-4 font-medium text-zinc-900">Doctor report</div>
            <div className="mt-1 text-[13px] text-zinc-500">One printable page before the appointment</div>
          </Link>
        )}
      </div>
      <p className="mt-12 border-t border-zinc-200 pt-5 text-[13px] text-zinc-500">
        Use Chrome and allow microphone access. Headphones stop Anvaya hearing herself.
      </p>
    </main>
  );
}
