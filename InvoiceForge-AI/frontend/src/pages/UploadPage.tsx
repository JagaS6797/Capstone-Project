import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { uploadInvoice } from "../api/client";

export default function UploadPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [drag, setDrag] = useState(false);

  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => { if (previewUrl) URL.revokeObjectURL(previewUrl); }, [previewUrl]);

  const isPdf = file?.type.includes("pdf");
  const isImage = file?.type.startsWith("image/");
  const sizeMB = file ? (file.size / (1024 * 1024)).toFixed(2) : null;

  async function onUpload() {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const res = await uploadInvoice(file);
      navigate(`/invoices/${res.document_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDrag(false);
    const f = e.dataTransfer.files?.[0];
    if (f) setFile(f);
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Dropzone */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Upload an invoice</h2>
        </div>
        <div className="p-6">
          <label
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={onDrop}
            className={`flex flex-col items-center justify-center text-center
              border-2 border-dashed rounded-2xl px-6 py-12 cursor-pointer transition
              ${drag ? "border-indigo-500 bg-indigo-50" : "border-slate-300 hover:border-indigo-400 hover:bg-slate-50"}`}
          >
            <div className="w-14 h-14 rounded-full bg-indigo-100 text-indigo-600 grid place-items-center mb-3">
              <svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="17 8 12 3 7 8" />
                <line x1="12" y1="3" x2="12" y2="15" />
              </svg>
            </div>
            <p className="font-medium text-slate-800">Drop your invoice here or click to browse</p>
            <p className="text-sm text-slate-500 mt-1">PDF, PNG, JPEG, WebP, or TIFF — up to 20 MB</p>
            <input
              type="file"
              accept="application/pdf,image/png,image/jpeg,image/webp,image/tiff"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="hidden"
            />
          </label>

          {file && (
            <div className="mt-4 flex items-center justify-between rounded-lg bg-slate-50 border border-slate-200 px-4 py-3">
              <div className="min-w-0">
                <p className="font-medium text-slate-800 truncate">{file.name}</p>
                <p className="text-xs text-slate-500">{file.type || "unknown"} · {sizeMB} MB</p>
              </div>
              <button
                onClick={() => setFile(null)}
                className="text-slate-400 hover:text-rose-600 text-sm"
                aria-label="remove"
              >
                ✕
              </button>
            </div>
          )}

          <div className="mt-6 flex gap-3">
            <button onClick={onUpload} disabled={!file || busy} className="btn-primary">
              {busy ? "Processing..." : "Process invoice"}
            </button>
            {file && !busy && (
              <button onClick={() => setFile(null)} className="btn-ghost">Reset</button>
            )}
          </div>

          {error && <p className="text-rose-600 mt-4 text-sm">{error}</p>}
        </div>
      </div>

      {/* Preview */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Preview</h2>
          {file && <span className="text-xs text-slate-500">{file.name}</span>}
        </div>
        <div className="p-4">
          {!previewUrl && (
            <div className="h-[480px] grid place-items-center text-slate-400 text-sm">
              Select a file to see a live preview here.
            </div>
          )}
          {previewUrl && isImage && (
            <img src={previewUrl} alt={file?.name} className="w-full h-auto rounded-xl border border-slate-200" />
          )}
          {previewUrl && isPdf && (
            <iframe src={previewUrl} title={file?.name} className="w-full h-[640px] rounded-xl border border-slate-200 bg-white" />
          )}
        </div>
      </div>
    </div>
  );
}
