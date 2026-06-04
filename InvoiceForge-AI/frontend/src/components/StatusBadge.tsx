export default function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    completed: "bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200",
    needs_review: "bg-amber-100 text-amber-800 ring-1 ring-amber-200",
    failed: "bg-rose-100 text-rose-700 ring-1 ring-rose-200",
    processing: "bg-sky-100 text-sky-700 ring-1 ring-sky-200",
    pending: "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
  };
  const cls = map[status] ?? "bg-slate-100 text-slate-700";
  return <span className={`badge ${cls}`}>{status}</span>;
}
