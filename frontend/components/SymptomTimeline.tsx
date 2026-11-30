import type { TimelineDay } from "@/lib/api";

const KIND_COLOR: Record<string, string> = {
  side_effect: "bg-amber-500", concern: "bg-red-500", wellbeing: "bg-sky-500", symptom: "bg-violet-500",
};

export default function SymptomTimeline({ days }: { days: TimelineDay[] }) {
  const names = Array.from(new Set(days.flatMap((d) => d.symptoms.map((s) => s.name))));
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full border-separate border-spacing-0 text-xs">
          <thead>
            <tr>
              <th className="w-28" />
              {days.map((d) => (
                <th key={d.date} className="pb-1.5 text-center text-[10px] font-normal tabular-nums text-zinc-400">
                  {new Date(d.date).getDate()}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="pr-2 text-zinc-500">Doses</td>
              {days.map((d) => {
                const total = (d.doses.taken || 0) + (d.doses.missed || 0) + (d.doses.partial || 0) + (d.doses.unclear || 0);
                const pct = total ? (d.doses.taken || 0) / total : null;
                return (
                  <td key={d.date} className="p-[2px]">
                    <div title={`${d.date}: ${d.doses.taken || 0}/${total} taken`}
                      className={`mx-auto h-3.5 w-full min-w-[12px] max-w-[18px] rounded-[3px] ${pct === null ? "bg-zinc-100" : pct >= 0.99 ? "bg-emerald-500" : pct >= 0.6 ? "bg-amber-400" : "bg-red-500"}`} />
                  </td>
                );
              })}
            </tr>
            {names.map((n) => (
              <tr key={n}>
                <td className="truncate pr-2 pt-1 capitalize text-zinc-600">{n.replace(/_/g, " ")}</td>
                {days.map((d) => {
                  const s = d.symptoms.find((x) => x.name === n);
                  return (
                    <td key={d.date} className="p-[2px] pt-1">
                      {s ? <div title={`${d.date}: "${s.quote_en || s.quote}"`} className={`mx-auto h-2 w-2 rounded-full ${KIND_COLOR[s.kind] || "bg-violet-500"}`} />
                        : <div className="mx-auto h-px w-2 bg-zinc-200" />}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {names.length === 0 && <p className="mt-2 text-sm text-zinc-500">No symptoms reported in the last 14 days.</p>}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-zinc-500">
        <span className="inline-flex items-center gap-1.5"><i className="h-1.5 w-1.5 rounded-full bg-amber-500" />side effect</span>
        <span className="inline-flex items-center gap-1.5"><i className="h-1.5 w-1.5 rounded-full bg-red-500" />concern / red flag</span>
        <span className="inline-flex items-center gap-1.5"><i className="h-1.5 w-1.5 rounded-full bg-sky-500" />well-being</span>
        <span className="text-zinc-400">Hover a dot for what they said.</span>
      </div>
    </div>
  );
}
