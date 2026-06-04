import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { getInvoice, invoiceFileUrl, type InvoiceDetail } from "../api/client";
import FilePreview from "../components/FilePreview";
import JsonView from "../components/JsonView";
import StatusBadge from "../components/StatusBadge";

export default function ResultsPage() {
  const { id = "" } = useParams();
  const { data, isLoading, error } = useQuery({
    queryKey: ["invoice", id],
    queryFn: () => getInvoice(id),
    refetchInterval: (q) => {
      const s = q.state.data?.status;
      return s === "pending" || s === "processing" ? 1500 : false;
    },
  });

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  if (error) return <p className="text-rose-600">{String(error)}</p>;
  if (!data) return null;

  const confidence = data.confidence_score != null ? Math.round(data.confidence_score * 100) : null;
  const failedRules = data.validations.filter((v) => v.status !== "passed").length;
  const isProcessing = data.status === "pending" || data.status === "processing";

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="card">
        <div className="p-5 flex flex-wrap items-center gap-4 justify-between">
          <div className="min-w-0">
            <div className="flex items-center gap-3">
              <h2 className="text-xl font-semibold text-slate-800 truncate">{data.filename}</h2>
              <StatusBadge status={data.status} />
            </div>
            <p className="text-sm text-slate-500 mt-1">
              Uploaded {new Date(data.uploaded_at).toLocaleString()}
            </p>
          </div>
          <div className="flex items-center gap-4">
            {confidence != null && <ConfidenceRing value={confidence} />}
            {data.status === "needs_review" && (
              <Link to={`/invoices/${id}/review`} className="btn-warning">
                Review & override
              </Link>
            )}
          </div>
        </div>
        {data.error && (
          <div className="px-5 pb-4 text-sm text-rose-700 bg-rose-50 border-t border-rose-100">
            {data.error}
          </div>
        )}
        {data.review_reason && (
          <div className="px-5 py-3 text-sm bg-amber-50 border-t border-amber-100 flex items-start gap-2">
            <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber-200 text-amber-900 text-xs font-bold">
              ✓
            </span>
            <div className="min-w-0">
              <p className="text-amber-900 font-medium">
                Human reviewed
                {data.reviewed_at && (
                  <span className="text-amber-700 font-normal">
                    {" "}· {new Date(data.reviewed_at).toLocaleString()}
                  </span>
                )}
              </p>
              <p className="text-amber-800 break-words">{data.review_reason}</p>
            </div>
          </div>
        )}
      </div>

      {/* File ‖ JSON */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Uploaded document</h3>
            <a href={invoiceFileUrl(id)} target="_blank" rel="noreferrer" className="text-xs text-indigo-600 hover:underline">
              Open original ↗
            </a>
          </div>
          <div className="p-4">
            <FilePreview src={invoiceFileUrl(id)} filename={data.filename} />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Extracted JSON</h3>
            {data.data && (
              <button
                onClick={() => navigator.clipboard.writeText(JSON.stringify(data.data, null, 2))}
                className="text-xs text-indigo-600 hover:underline"
              >
                Copy
              </button>
            )}
          </div>
          <div className="p-4">
            {isProcessing && (
              <div className="h-[420px] grid place-items-center text-slate-400 text-sm">
                Pipeline running…
              </div>
            )}
            {!isProcessing && data.data && (
              <>
                <KeyFacts data={data.data} />
                <JsonView data={data.data} />
              </>
            )}
            {!isProcessing && !data.data && (
              <div className="h-[420px] grid place-items-center text-slate-400 text-sm">
                No extracted data.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Validation + Corrections */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ValidationCard data={data} failedCount={failedRules} />
        {data.corrections.length > 0 && <CorrectionsCard data={data} />}
      </div>
    </div>
  );
}

/* ───── helpers ───── */

function ConfidenceRing({ value }: { value: number }) {
  const color = value >= 90 ? "text-emerald-500" : value >= 70 ? "text-amber-500" : "text-rose-500";
  const r = 22;
  const c = 2 * Math.PI * r;
  const off = c - (value / 100) * c;
  return (
    <div className="relative w-14 h-14">
      <svg viewBox="0 0 56 56" className={`w-14 h-14 -rotate-90 ${color}`}>
        <circle cx="28" cy="28" r={r} stroke="currentColor" strokeOpacity="0.15" strokeWidth="6" fill="none" />
        <circle
          cx="28" cy="28" r={r}
          stroke="currentColor" strokeWidth="6" fill="none"
          strokeDasharray={c} strokeDashoffset={off} strokeLinecap="round"
        />
      </svg>
      <span className="absolute inset-0 grid place-items-center text-xs font-semibold text-slate-700">
        {value}%
      </span>
    </div>
  );
}

function KeyFacts({ data }: { data: Record<string, unknown> }) {
  const facts: Array<[string, unknown]> = [
    ["Invoice #", data.invoice_number],
    ["Vendor", data.vendor_name],
    ["Date", data.invoice_date],
    ["Due", data.due_date],
    ["Total", data.total != null ? `${data.currency ?? ""} ${data.total}` : null],
    ["Tax", data.tax],
  ];
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4">
      {facts.map(([k, v]) => (
        <div key={k} className="rounded-lg bg-gradient-to-br from-indigo-50 to-white border border-slate-200 px-3 py-2">
          <p className="text-[10px] uppercase tracking-wide text-slate-500">{k}</p>
          <p className="text-sm font-semibold text-slate-800 truncate">{v == null || v === "" ? "—" : String(v)}</p>
        </div>
      ))}
    </div>
  );
}

function ValidationCard({ data, failedCount }: { data: InvoiceDetail; failedCount: number }) {
  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Validation log</h3>
        <span className={`badge ${failedCount === 0 ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"}`}>
          {failedCount === 0 ? "All passed" : `${failedCount} failed`}
        </span>
      </div>
      <ul className="divide-y divide-slate-100">
        {data.validations.map((v, i) => {
          const ok = v.status === "passed";
          return (
            <li key={i} className="px-5 py-3 flex items-start gap-3 text-sm">
              <span className={`mt-0.5 w-5 h-5 rounded-full grid place-items-center text-white text-[11px] ${ok ? "bg-emerald-500" : "bg-rose-500"}`}>
                {ok ? "✓" : "!"}
              </span>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-slate-700">{v.rule}</p>
                {v.detail && <p className="text-xs text-slate-500 mt-0.5">{v.detail}</p>}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function CorrectionsCard({ data }: { data: InvoiceDetail }) {
  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Correction attempts</h3>
        <span className="badge bg-indigo-100 text-indigo-700">{data.corrections.length}</span>
      </div>
      <div className="p-4 space-y-3">
        {data.corrections.map((c) => (
          <details key={c.attempt} className="rounded-xl border border-slate-200 bg-slate-50/50">
            <summary className="cursor-pointer px-4 py-2 font-medium text-sm text-slate-700 flex items-center justify-between">
              <span>Attempt #{c.attempt}</span>
              <span className="text-xs text-slate-500">{new Date(c.created_at).toLocaleTimeString()}</span>
            </summary>
            {c.reason && <p className="px-4 pb-2 text-xs text-slate-500 whitespace-pre-wrap">{c.reason}</p>}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 p-3 text-xs">
              <div>
                <p className="text-[10px] uppercase tracking-wide text-rose-600 mb-1">Before</p>
                <JsonView data={c.before_json} />
              </div>
              <div>
                <p className="text-[10px] uppercase tracking-wide text-emerald-600 mb-1">After</p>
                <JsonView data={c.after_json} />
              </div>
            </div>
          </details>
        ))}
      </div>
    </div>
  );
}
