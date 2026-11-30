"use client";
import { ackAlert, type Alert } from "@/lib/api";

const PRIO: Record<string, string> = {
  red: "bg-red-600 text-white",
  high: "bg-orange-500 text-white",
  normal: "bg-stone-200 text-stone-700",
};
const PRIO_LABEL: Record<string, string> = { red: "URGENT", high: "High", normal: "Info" };

export function ago(iso: string) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

export default function AlertsInbox({ alerts, onChange }: { alerts: Alert[]; onChange: () => void }) {
  const open = alerts.filter((a) => !a.acknowledged_at);
  const done = alerts.filter((a) => a.acknowledged_at).slice(0, 4);
  return (
    <section className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        Alerts {open.length > 0 && <span className="rounded-full bg-red-600 px-2 text-sm text-white">{open.length}</span>}
      </h2>
      <ul className="mt-3 space-y-2">
        {open.length === 0 && <li className="text-stone-500">No open alerts.</li>}
        {[...open, ...done].map((a) => (
          <li key={a.id}
            className={`flex items-start gap-3 rounded-xl border p-3 ${a.acknowledged_at ? "border-stone-100 opacity-60" : a.priority === "red" ? "border-red-300 bg-red-50" : "border-stone-200"}`}>
            <span className={`mt-0.5 shrink-0 rounded-md px-2 py-0.5 text-xs font-bold ${PRIO[a.priority]}`}>{PRIO_LABEL[a.priority]}</span>
            <div className="flex-1">
              <div className="text-sm text-stone-500">{a.patient_name} · {ago(a.created_at)}</div>
              <div className="text-stone-900">{a.message}</div>
            </div>
            {a.acknowledged_at ? (
              <span className="shrink-0 text-xs text-stone-500">✓ seen</span>
            ) : (
              <button onClick={() => ackAlert(a.id).then(onChange)}
                className="shrink-0 rounded-lg border border-stone-300 px-3 py-1 text-sm hover:bg-stone-100">Acknowledge</button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
