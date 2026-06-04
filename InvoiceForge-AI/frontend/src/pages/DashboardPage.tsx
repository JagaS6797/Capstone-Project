import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { listInvoices } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["invoices"],
    queryFn: listInvoices,
    refetchInterval: 3000,
  });

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  if (error) return <p className="text-rose-600">{String(error)}</p>;

  const stats = {
    total: data?.length ?? 0,
    completed: data?.filter((d) => d.status === "completed").length ?? 0,
    review: data?.filter((d) => d.status === "needs_review").length ?? 0,
    failed: data?.filter((d) => d.status === "failed").length ?? 0,
  };

  return (
    <div className="space-y-6">
      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Stat label="Total" value={stats.total} color="from-indigo-500 to-indigo-700" />
        <Stat label="Completed" value={stats.completed} color="from-emerald-500 to-emerald-700" />
        <Stat label="Needs review" value={stats.review} color="from-amber-500 to-amber-600" />
        <Stat label="Failed" value={stats.failed} color="from-rose-500 to-rose-700" />
      </div>

      {/* Invoice table */}
      <div className="card overflow-hidden">
        <div className="card-header">
          <h3 className="card-title">Recent invoices</h3>
          <span className="text-xs text-slate-500">Auto-refreshing</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="px-5 py-3 text-left font-medium">Filename</th>
                <th className="px-5 py-3 text-left font-medium">Status</th>
                <th className="px-5 py-3 text-left font-medium">Confidence</th>
                <th className="px-5 py-3 text-left font-medium">Uploaded</th>
                <th className="px-5 py-3"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data?.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center text-slate-400">
                    No invoices yet — upload one to get started.
                  </td>
                </tr>
              )}
              {data?.map((inv) => (
                <tr key={inv.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 font-medium text-slate-800 truncate max-w-[280px]">{inv.filename}</td>
                  <td className="px-5 py-3"><StatusBadge status={inv.status} /></td>
                  <td className="px-5 py-3">
                    {inv.confidence_score == null ? (
                      <span className="text-slate-400">—</span>
                    ) : (
                      <ConfidenceBar value={Math.round(inv.confidence_score * 100)} />
                    )}
                  </td>
                  <td className="px-5 py-3 text-slate-500">{new Date(inv.uploaded_at).toLocaleString()}</td>
                  <td className="px-5 py-3 text-right">
                    <Link to={`/invoices/${inv.id}`} className="text-indigo-600 hover:underline text-sm">
                      View →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className={`rounded-2xl text-white p-5 shadow-sm bg-gradient-to-br ${color}`}>
      <p className="text-xs uppercase tracking-wide opacity-80">{label}</p>
      <p className="text-3xl font-semibold mt-1">{value}</p>
    </div>
  );
}

function ConfidenceBar({ value }: { value: number }) {
  const color = value >= 90 ? "bg-emerald-500" : value >= 70 ? "bg-amber-500" : "bg-rose-500";
  return (
    <div className="flex items-center gap-2 w-32">
      <div className="flex-1 h-1.5 rounded-full bg-slate-200 overflow-hidden">
        <div className={`h-full ${color}`} style={{ width: `${value}%` }} />
      </div>
      <span className="text-xs text-slate-600 font-medium w-10">{value}%</span>
    </div>
  );
}
