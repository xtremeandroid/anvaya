"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import AlertsInbox, { ago } from "@/components/AlertsInbox";
import MedicineEditor from "@/components/MedicineEditor";
import StatusBadge, { REASON_LABEL } from "@/components/StatusBadge";
import SymptomTimeline from "@/components/SymptomTimeline";
import {
  getAlerts, getCalls, getPatients, getTimeline, LANG_NAME, retryNow, ring,
  type Alert, type CallRow, type Patient, type TimelineDay,
} from "@/lib/api";

const OUTCOME: Record<string, string> = {
  completed: "completed", red_flag: "🚨 red flag", later: "asked to call later", no_response: "no response",
  no_answer: "not answered", hung_up: "hung up", concern_recorded: "patient called in",
};

function PatientCard({ p, tick, onEdit }: { p: Patient; tick: number; onEdit: () => void }) {
  const [timeline, setTimeline] = useState<TimelineDay[]>([]);
  const [calls, setCalls] = useState<CallRow[]>([]);
  const [rang, setRang] = useState(false);
  useEffect(() => {
    getTimeline(p.id).then(setTimeline).catch(() => {});
    getCalls(p.id).then(setCalls).catch(() => {});
  }, [p.id, tick]);
  const cg = p.caregivers[0];
  const scheduled = calls.filter((c) => c.status === "scheduled");
  const recent = calls.filter((c) => c.status !== "scheduled").slice(0, 4);
  const slots = ["morning", "evening"].filter((s) => p.today.some((t) => t.slot === s));

  return (
    <section className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-2xl font-semibold">{p.name}</h2>
          <div className="text-sm text-stone-500">
            {p.age} · {p.city} · {LANG_NAME[p.language]} · {p.conditions.join(", ")}
            {cg && <> · caregiver {cg.name} ({cg.relation}, {cg.city})</>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => ring(p.id).then(() => setRang(true))}
            className="rounded-lg bg-teal-700 px-3 py-1.5 text-sm font-semibold text-white hover:bg-teal-600">
            {rang ? "Ringing… (open their phone)" : "📞 Ring now"}
          </button>
          <Link href={`/call/${p.id}`} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm hover:bg-stone-50">Their phone</Link>
          <button onClick={onEdit} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm hover:bg-stone-50">Schedule & medicines</button>
          <Link href={`/report/${p.id}`} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm hover:bg-stone-50">Doctor report</Link>
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div>
          <h3 className="text-sm font-semibold uppercase tracking-wide text-stone-500">Today</h3>
          {slots.map((slot) => (
            <div key={slot} className="mt-2">
              <div className="text-xs text-stone-400">{slot} · {p.call_times[slot]}</div>
              <ul className="mt-1 space-y-1">
                {p.today.filter((t) => t.slot === slot).map((t) => (
                  <li key={`${t.medicine_id}${slot}`} className="flex items-center gap-2">
                    <span className="w-28 font-medium">{t.brand}</span>
                    <StatusBadge status={t.status} />
                    {t.reason && <span className="text-sm text-red-700">— {REASON_LABEL[t.reason] || t.reason}</span>}
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <h3 className="mt-5 text-sm font-semibold uppercase tracking-wide text-stone-500">Stock forecast</h3>
          <ul className="mt-1 space-y-1">
            {p.forecast.map((f) => (
              <li key={f.medicine_id} className={f.low ? "font-semibold text-red-700" : "text-stone-700"}>
                {f.low ? "⚠️ " : ""}{f.brand} runs out in {f.days_left} day{f.days_left === 1 ? "" : "s"}
                <span className="ml-1 text-xs font-normal text-stone-400">({f.stock} left)</span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold uppercase tracking-wide text-stone-500">Last 14 days</h3>
          <div className="mt-2"><SymptomTimeline days={timeline} /></div>
          <h3 className="mt-5 text-sm font-semibold uppercase tracking-wide text-stone-500">Calls</h3>
          <ul className="mt-1 space-y-1 text-sm">
            {scheduled.map((c) => (
              <li key={c.id} className="flex items-center gap-2 text-stone-700">
                🔁 Retry #{c.attempt} ({c.slot}) at {c.scheduled_at ? new Date(c.scheduled_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : ""}
                <button onClick={() => retryNow(c.id).then(() => setRang(true))} className="rounded border border-stone-300 px-2 text-xs hover:bg-stone-50">Retry now</button>
              </li>
            ))}
            {recent.map((c) => (
              <li key={c.id} className="text-stone-600">
                {c.direction === "inbound" ? "📲 Patient called" : `📞 ${c.slot} call`} · {OUTCOME[c.outcome || ""] || c.outcome || c.status}
                {c.started_at && <span className="text-stone-400"> · {ago(c.started_at)}</span>}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

export default function Dashboard() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [editing, setEditing] = useState<Patient | null>(null);
  const [tick, setTick] = useState(0);
  const refresh = useCallback(() => {
    getPatients().then(setPatients).catch(() => {});
    getAlerts().then(setAlerts).catch(() => {});
    setTick((t) => t + 1);
  }, []);
  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, [refresh]);

  const urgent = alerts.find((a) => a.priority === "red" && !a.acknowledged_at);

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <Link href="/" className="text-sm text-stone-500 hover:underline">← Anvaya</Link>
          <h1 className="text-3xl font-bold text-teal-900">Family dashboard</h1>
        </div>
        <div className="text-sm text-stone-500">Signed in as <b>Rohan Sharma</b> (demo) · updates every 5 s</div>
      </header>

      {urgent && (
        <div className="mt-4 animate-pulse rounded-2xl border-2 border-red-500 bg-red-50 p-4 text-red-900">
          <div className="font-bold">🚨 URGENT — {urgent.patient_name}</div>
          <div>{urgent.message}</div>
        </div>
      )}

      <div className="mt-5"><AlertsInbox alerts={alerts} onChange={refresh} /></div>
      <div className="mt-5 space-y-5">
        {patients.map((p) => <PatientCard key={p.id} p={p} tick={tick} onEdit={() => setEditing(p)} />)}
      </div>
      {editing && <MedicineEditor patient={editing} onClose={(changed) => { setEditing(null); if (changed) refresh(); }} />}
    </main>
  );
}
