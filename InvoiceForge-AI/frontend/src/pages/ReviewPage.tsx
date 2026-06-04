import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getInvoice, invoiceFileUrl, reviewInvoice, type InvoiceDetail } from "../api/client";
import FilePreview from "../components/FilePreview";

export default function ReviewPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [doc, setDoc] = useState<InvoiceDetail | null>(null);
  const [json, setJson] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getInvoice(id).then((d) => {
      setDoc(d);
      setJson(JSON.stringify(d.data ?? {}, null, 2));
    });
  }, [id]);

  async function onSubmit() {
    setBusy(true);
    setError(null);
    try {
      const parsed = JSON.parse(json);
      await reviewInvoice(id, parsed, reason || undefined);
      navigate(`/invoices/${id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  function format() {
    try {
      setJson(JSON.stringify(JSON.parse(json), null, 2));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-800">Human review</h2>
          <p className="text-sm text-slate-500">
            Edit the extracted JSON to override and mark the invoice as completed.
          </p>
        </div>
        <button onClick={() => navigate(-1)} className="btn-ghost">← Back</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Original */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Original document</h3>
            {doc && <span className="text-xs text-slate-500 truncate ml-2">{doc.filename}</span>}
          </div>
          <div className="p-4">
            <FilePreview src={invoiceFileUrl(id)} filename={doc?.filename} />
          </div>
        </div>

        {/* Editor */}
        <div className="card flex flex-col">
          <div className="card-header">
            <h3 className="card-title">Override JSON</h3>
            <button onClick={format} className="text-xs text-indigo-600 hover:underline">Format</button>
          </div>
          <div className="p-4 flex-1 flex flex-col gap-3">
            <textarea
              value={json}
              onChange={(e) => setJson(e.target.value)}
              spellCheck={false}
              className="flex-1 min-h-[460px] font-mono text-sm border border-slate-200 rounded-xl p-3 bg-slate-50 json-scroll focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <input
              type="text"
              placeholder="Reason for override (optional)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full border border-slate-200 rounded-lg p-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <div className="flex gap-3">
              <button onClick={onSubmit} disabled={busy} className="btn-primary">
                {busy ? "Saving…" : "Save override"}
              </button>
              <button onClick={() => navigate(-1)} className="btn-ghost">Cancel</button>
            </div>
            {error && <p className="text-rose-600 text-sm">{error}</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
