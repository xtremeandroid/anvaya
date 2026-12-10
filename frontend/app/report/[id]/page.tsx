"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getReport, LANG_NAME, type Report } from "@/lib/api";
import { REASON_LABEL } from "@/components/StatusBadge";
import Icon from "@/components/Icon";
import InsightList from "@/components/InsightList";

const fmt = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const human = (s: string) => s.replace(/_/g, " ");
const TREND: Record<string, string> = { rising: "↑ rising", falling: "↓ falling", stable: "→ stable" };
const TREND_CLS: Record<string, string> = { rising: "text-red-700", falling: "text-emerald-700", stable: "text-zinc-500" };

function H2({ children, tone = "default" }: { children: React.ReactNode; tone?: "default" | "red" }) {
  return (
    <h2 className={`border-b pb-1 text-[10.5px] font-semibold uppercase tracking-[0.08em] ${tone === "red" ? "border-red-200 text-red-700" : "border-zinc-200 text-zinc-500"}`}>
      {children}
    </h2>
  );
}

export default function ReportPage({ params }: { params: { id: string } }) {
  const [r, setR] = useState<Report | null>(null);
  useEffect(() => { getReport(Number(params.id)).then(setR).catch(() => {}); }, [params.id]);
  if (!r) return <main className="p-10 text-sm text-zinc-500">Loading report…</main>;
  const totalMissed = Object.values(r.missed_reasons).reduce((a, b) => a + b, 0);

  return (
    <div className="min-h-screen bg-zinc-100 py-6 print:bg-white print:py-0">
      <div className="no-print mx-auto mb-4 flex max-w-[210mm] items-center justify-between px-1">
        <Link href="/dashboard" className="inline-flex items-center gap-1.5 text-sm text-zinc-500 hover:text-zinc-900">
          <Icon name="arrow-left" size={15} /> Dashboard
        </Link>
        <button onClick={() => window.print()} className="btn-primary h-9 px-4">
          <Icon name="printer" size={15} />Print / Save PDF
        </button>
      </div>

      <main className="mx-auto max-w-[210mm] rounded-sm border border-zinc-200 bg-white px-10 py-9 text-[12.5px] leading-snug text-zinc-900 shadow-sm print:max-w-none print:rounded-none print:border-0 print:px-0 print:py-0 print:shadow-none">
        <header className="flex items-end justify-between gap-6 border-b-2 border-zinc-900 pb-3">
          <div>
            <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-accent">Anvaya · Pre-visit report</div>
            <h1 className="mt-1 text-[22px] font-semibold tracking-tight">{r.patient.name}, <span className="tabular-nums">{r.patient.age}</span></h1>
            <div className="mt-0.5 text-zinc-600">{r.patient.conditions.join(" · ")} — {r.patient.city} — speaks {LANG_NAME[r.patient.language]}</div>
            {r.patient.notes && <div className="mt-1 text-[11.5px] text-zinc-500">Last instructions: {r.patient.notes}</div>}
          </div>
          <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 text-right text-[12px]">
            <dt className="text-zinc-500">Period</dt><dd className="tabular-nums">{fmt(r.period.from)} – {fmt(r.period.to)} (30 days)</dd>
            <dt className="text-zinc-500">Caregiver</dt><dd>{r.patient.caregivers.join(", ")}</dd>
            <dt className="text-zinc-500">Calls answered</dt><dd className="tabular-nums">{r.calls.completed}/{r.calls.scheduled}</dd>
          </dl>
        </header>

        <section className="mt-5">
          <H2>Medicine adherence</H2>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-[26px] font-semibold leading-none tracking-tight tabular-nums">{r.overall_pct}%</span>
            <span className="text-zinc-500">overall, from patient self-report</span>
          </div>
          <table className="mt-2 w-full tabular-nums">
            <thead className="text-left text-[11px] text-zinc-500">
              <tr className="border-b border-zinc-200">
                <th className="py-1 font-medium">Medicine</th>
                <th className="w-14 text-right font-medium">Taken</th><th className="w-14 text-right font-medium">Partial</th>
                <th className="w-14 text-right font-medium">Missed</th><th className="w-14 text-right font-medium">Unclear</th>
                <th className="w-52 pl-5 font-medium">Adherence</th>
              </tr>
            </thead>
            <tbody>
              {r.adherence.map((a) => (
                <tr key={a.medicine_id} className="border-b border-zinc-100">
                  <td className="py-1.5"><span className="font-semibold">{a.brand}</span> {a.dose} <span className="text-zinc-500">· {a.purpose}</span></td>
                  <td className="text-right">{a.taken}</td><td className="text-right">{a.partial}</td>
                  <td className={`text-right ${a.missed ? "font-medium text-red-700" : ""}`}>{a.missed}</td><td className="text-right">{a.unclear}</td>
                  <td className="pl-5">
                    <div className="flex items-center gap-2">
                      <div className="h-1.5 flex-1 rounded-full bg-zinc-100">
                        <div className={`h-1.5 rounded-full ${a.pct >= 90 ? "bg-emerald-600" : a.pct >= 75 ? "bg-amber-500" : "bg-red-600"}`} style={{ width: `${a.pct}%` }} />
                      </div>
                      <span className="w-9 text-right font-semibold">{a.pct}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {r.insights.length > 0 && (
          <section className="mt-5">
            <H2>Patterns for review (last 14 days)</H2>
            <div className="mt-2"><InsightList items={r.insights} compact /></div>
          </section>
        )}

        <div className="mt-5 grid grid-cols-2 gap-8">
          <section>
            <H2>Why doses were missed</H2>
            {totalMissed === 0 ? <p className="mt-1.5 text-zinc-500">No reasons recorded.</p> : (
              <ul className="mt-1.5 space-y-0.5">
                {Object.entries(r.missed_reasons).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                  <li key={k} className="flex justify-between"><span className="capitalize">{REASON_LABEL[k] || k}</span><span className="font-semibold tabular-nums">{v}×</span></li>
                ))}
              </ul>
            )}
            <div className="mt-5"><H2>Well-being</H2></div>
            <p className="mt-1.5">Poor sleep on <b className="tabular-nums">{r.wellbeing.sleep_bad_days}</b> day(s); low appetite on <b className="tabular-nums">{r.wellbeing.appetite_bad_days}</b> day(s).</p>
            <div className="mt-5"><H2>Pill counts vs reported doses</H2></div>
            {r.pill_counts.length === 0 ? <p className="mt-1.5 text-zinc-500">No counts taken in this period.</p> : (
              <table className="mt-1 w-full tabular-nums">
                <thead className="text-left text-[11px] text-zinc-500">
                  <tr><th className="font-medium">Date</th><th className="font-medium">Medicine</th>
                    <th className="text-right font-medium">Expected</th><th className="text-right font-medium">Counted</th></tr>
                </thead>
                <tbody>
                  {r.pill_counts.map((c, i) => (
                    <tr key={i} className="border-b border-zinc-100 last:border-0">
                      <td className="py-1">{fmt(c.date)}</td><td>{c.brand}</td>
                      <td className="text-right">{c.expected}</td>
                      <td className={`text-right ${c.mismatch ? "font-semibold text-amber-700" : ""}`}>{c.reported}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
          <section>
            <H2>Symptom trends</H2>
            {r.symptoms.length === 0 ? <p className="mt-1.5 text-zinc-500">None reported.</p> : (
              <table className="mt-1 w-full tabular-nums">
                <tbody>
                  {r.symptoms.map((s) => (
                    <tr key={s.name} className="border-b border-zinc-100 last:border-0">
                      <td className="py-1 capitalize">{human(s.name)}</td><td className="text-right font-semibold">{s.count}×</td>
                      <td className="pl-3 text-zinc-500">{fmt(s.first)}–{fmt(s.last)}</td>
                      <td className={`text-right ${TREND_CLS[s.trend] || ""}`}>{TREND[s.trend]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </div>

        <section className="mt-5">
          <H2 tone="red">Red-flag events</H2>
          {r.red_flags.length === 0 ? <p className="mt-1.5 text-zinc-500">None in this period.</p> : (
            <ul className="mt-1.5 space-y-1">
              {r.red_flags.map((f, i) => (
                <li key={i} className="flex gap-3 border-l-2 border-red-500 pl-2.5">
                  <span className="w-12 shrink-0 font-semibold tabular-nums">{fmt(f.date)}</span>
                  <span>
                    {f.message}
                    {f.acknowledged_minutes !== null && <span className="text-zinc-500"> Caregiver acknowledged in <span className="tabular-nums">{f.acknowledged_minutes}</span> min.</span>}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="mt-5">
          <H2>In the patient&apos;s words</H2>
          <ul className="mt-2 space-y-2">
            {r.concerns.map((c, i) => (
              <li key={i} className="border-l-2 border-zinc-300 pl-3">
                <div className="italic text-zinc-800">&ldquo;{c.quote_en || c.quote}&rdquo;</div>
                <div className="mt-0.5 text-[11px] text-zinc-500">{c.quote_en ? <>Original: {c.quote} · </> : <>(translation unavailable) · </>}<span className="tabular-nums">{fmt(c.date)}</span></div>
              </li>
            ))}
          </ul>
        </section>

        <footer className="mt-6 border-t border-zinc-200 pt-2 text-[10.5px] leading-relaxed text-zinc-500">
          Self-reported by the patient during short daily voice calls with Anvaya. Not a diagnosis. Anvaya never changes doses;
          pill counts are cross-checked against reported doses (a gap of more than 2 is highlighted); please also confirm against clinic readings.
        </footer>
      </main>
    </div>
  );
}
