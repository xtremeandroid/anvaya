"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getReport, LANG_NAME, type Report } from "@/lib/api";
import { REASON_LABEL } from "@/components/StatusBadge";

const fmt = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const human = (s: string) => s.replace(/_/g, " ");
const TREND: Record<string, string> = { rising: "↑ rising", falling: "↓ falling", stable: "→ stable" };

export default function ReportPage({ params }: { params: { id: string } }) {
  const [r, setR] = useState<Report | null>(null);
  useEffect(() => { getReport(Number(params.id)).then(setR).catch(() => {}); }, [params.id]);
  if (!r) return <main className="p-10 text-stone-500">Loading report…</main>;
  const totalMissed = Object.values(r.missed_reasons).reduce((a, b) => a + b, 0);

  return (
    <main className="mx-auto max-w-[210mm] bg-white px-8 py-8 text-[13px] leading-snug text-stone-900 print:px-0 print:py-0">
      <div className="no-print mb-4 flex justify-between">
        <Link href="/dashboard" className="text-sm text-stone-500 hover:underline">← Dashboard</Link>
        <button onClick={() => window.print()} className="rounded-lg bg-teal-700 px-4 py-1.5 text-sm font-semibold text-white">Print / Save PDF</button>
      </div>

      <header className="flex items-end justify-between border-b-2 border-teal-800 pb-2">
        <div>
          <div className="text-xs uppercase tracking-widest text-teal-800">Anvaya pre-visit report</div>
          <h1 className="text-2xl font-bold">{r.patient.name}, {r.patient.age}</h1>
          <div className="text-stone-600">{r.patient.conditions.join(" · ")} — {r.patient.city} — speaks {LANG_NAME[r.patient.language]}</div>
        </div>
        <div className="text-right text-stone-600">
          <div>{fmt(r.period.from)} – {fmt(r.period.to)} (30 days)</div>
          <div>Caregiver: {r.patient.caregivers.join(", ")}</div>
          <div>Calls answered: {r.calls.completed}/{r.calls.scheduled}</div>
        </div>
      </header>

      <section className="mt-4">
        <h2 className="text-sm font-bold uppercase tracking-wide text-teal-800">Medicine adherence · overall {r.overall_pct}%</h2>
        <table className="mt-1 w-full">
          <thead className="text-left text-stone-500">
            <tr><th className="py-1">Medicine</th><th>Taken</th><th>Partial</th><th>Missed</th><th>Unclear</th><th className="w-48">Adherence</th></tr>
          </thead>
          <tbody>
            {r.adherence.map((a) => (
              <tr key={a.medicine_id} className="border-t border-stone-200">
                <td className="py-1"><b>{a.brand}</b> {a.dose} <span className="text-stone-500">({a.purpose})</span></td>
                <td>{a.taken}</td><td>{a.partial}</td><td>{a.missed}</td><td>{a.unclear}</td>
                <td>
                  <div className="flex items-center gap-2">
                    <div className="h-2.5 flex-1 rounded bg-stone-200">
                      <div className={`h-2.5 rounded ${a.pct >= 90 ? "bg-green-600" : a.pct >= 75 ? "bg-amber-500" : "bg-red-600"}`} style={{ width: `${a.pct}%` }} />
                    </div>
                    <b className="w-10 text-right">{a.pct}%</b>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <div className="mt-4 grid grid-cols-2 gap-6">
        <section>
          <h2 className="text-sm font-bold uppercase tracking-wide text-teal-800">Why doses were missed</h2>
          {totalMissed === 0 ? <p className="text-stone-500">No reasons recorded.</p> : (
            <ul className="mt-1 space-y-0.5">
              {Object.entries(r.missed_reasons).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                <li key={k} className="flex justify-between"><span className="capitalize">{REASON_LABEL[k] || k}</span><b>{v}×</b></li>
              ))}
            </ul>
          )}
          <h2 className="mt-4 text-sm font-bold uppercase tracking-wide text-teal-800">Well-being</h2>
          <p>Poor sleep on {r.wellbeing.sleep_bad_days} day(s); low appetite on {r.wellbeing.appetite_bad_days} day(s).</p>
        </section>
        <section>
          <h2 className="text-sm font-bold uppercase tracking-wide text-teal-800">Symptom trends</h2>
          {r.symptoms.length === 0 ? <p className="text-stone-500">None reported.</p> : (
            <table className="mt-1 w-full">
              <tbody>
                {r.symptoms.map((s) => (
                  <tr key={s.name} className="border-t border-stone-100">
                    <td className="py-0.5 capitalize">{human(s.name)}</td><td>{s.count}×</td>
                    <td className="text-stone-500">{fmt(s.first)}–{fmt(s.last)}</td><td>{TREND[s.trend]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>

      <section className="mt-4">
        <h2 className="text-sm font-bold uppercase tracking-wide text-red-700">Red-flag events</h2>
        {r.red_flags.length === 0 ? <p className="text-stone-500">None in this period.</p> : (
          <ul className="mt-1 space-y-1">
            {r.red_flags.map((f, i) => (
              <li key={i} className="rounded border border-red-200 bg-red-50 px-2 py-1">
                <b>{fmt(f.date)}</b> — {f.message}
                {f.acknowledged_minutes !== null && <span className="text-stone-600"> Caregiver acknowledged in {f.acknowledged_minutes} min.</span>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="mt-4">
        <h2 className="text-sm font-bold uppercase tracking-wide text-teal-800">In the patient's words</h2>
        <ul className="mt-1 space-y-1.5">
          {r.concerns.map((c, i) => (
            <li key={i} className="border-l-4 border-teal-700 pl-3">
              <div className="italic">"{c.quote_en || c.quote}"</div>
              <div className="text-xs text-stone-500">{c.quote_en ? <>Original: {c.quote} · </> : <>(translation unavailable) · </>}{fmt(c.date)}</div>
            </li>
          ))}
        </ul>
      </section>

      <footer className="mt-6 border-t border-stone-300 pt-2 text-xs text-stone-500">
        Self-reported by the patient during short daily voice calls with Anvaya. Not a diagnosis. Anvaya never changes doses;
        please confirm adherence against pill counts and clinic readings.
      </footer>
    </main>
  );
}
