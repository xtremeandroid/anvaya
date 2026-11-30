import type { TimelineDay } from "@/lib/api";

const KIND_COLOR: Record<string, string> = {
  side_effect: "bg-orange-500", concern: "bg-red-500", wellbeing: "bg-sky-500", symptom: "bg-purple-500",
};

export default function SymptomTimeline({ days }: { days: TimelineDay[] }) {
  const names = Array.from(new Set(days.flatMap((d) => d.symptoms.map((s) => s.name))));
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr>
              <th className="w-32" />
              {days.map((d) => (
                <th key={d.date} className="px-0.5 pb-1 font-normal text-stone-400">
                  {new Date(d.date).getDate()}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="pr-2 text-stone-500">doses</td>
              {days.map((d) => {
                const total = (d.doses.taken || 0) + (d.doses.missed || 0) + (d.doses.partial || 0) + (d.doses.unclear || 0);
                const pct = total ? (d.doses.taken || 0) / total : null;
                return (
                  <td key={d.date} className="px-0.5 py-0.5">
                    <div title={`${d.date}: ${d.doses.taken || 0}/${total} taken`}
                      className={`mx-auto h-4 w-4 rounded ${pct === null ? "bg-stone-100" : pct >= 0.99 ? "bg-green-500" : pct >= 0.6 ? "bg-amber-400" : "bg-red-500"}`} />
                  </td>
                );
              })}
            </tr>
            {names.map((n) => (
              <tr key={n}>
                <td className="pr-2 capitalize text-stone-600">{n.replace(/_/g, " ")}</td>
                {days.map((d) => {
                  const s = d.symptoms.find((x) => x.name === n);
                  return (
                    <td key={d.date} className="px-0.5 py-0.5">
                      {s ? <div title={`${d.date}: "${s.quote_en || s.quote}"`} className={`mx-auto h-4 w-4 rounded-full ${KIND_COLOR[s.kind] || "bg-purple-500"}`} />
                        : <div className="mx-auto h-4 w-4" />}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {names.length === 0 && <p className="mt-2 text-sm text-stone-500">No symptoms reported in the last 14 days.</p>}
      <div className="mt-2 flex flex-wrap gap-3 text-xs text-stone-500">
        <span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-orange-500" />side effect</span>
        <span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-red-500" />concern / red flag</span>
        <span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-sky-500" />well-being</span>
        <span>Hover a dot for what they said.</span>
      </div>
    </div>
  );
}
