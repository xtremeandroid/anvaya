const STYLES: Record<string, string> = {
  taken: "bg-green-100 text-green-800 border-green-300",
  missed: "bg-red-100 text-red-800 border-red-300",
  partial: "bg-orange-100 text-orange-800 border-orange-300",
  unclear: "bg-amber-100 text-amber-800 border-amber-300",
  pending: "bg-stone-100 text-stone-600 border-stone-300",
};
const ICON: Record<string, string> = { taken: "✓", missed: "✕", partial: "½", unclear: "?", pending: "…" };

export default function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold ${STYLES[status] || STYLES.pending}`}>
      {ICON[status] || "•"} {status}
    </span>
  );
}

export const REASON_LABEL: Record<string, string> = {
  forgot: "forgot", side_effect: "side effect", ran_out: "ran out", felt_fine: "felt fine", other: "other reason",
};
