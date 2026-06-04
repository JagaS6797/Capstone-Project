interface Props {
  src: string;
  mime?: string | null;
  filename?: string;
  className?: string;
}

/** Inline preview for image or PDF (embedded). */
export default function FilePreview({ src, mime, filename, className }: Props) {
  const isPdf = (mime ?? "").includes("pdf") || (filename ?? "").toLowerCase().endsWith(".pdf");
  return (
    <div className={`overflow-hidden rounded-xl border border-slate-200 bg-slate-50 ${className ?? ""}`}>
      {isPdf ? (
        <iframe src={src} title={filename ?? "Document"} className="w-full h-[680px] bg-white" />
      ) : (
        <img src={src} alt={filename ?? "Invoice"} className="w-full h-auto bg-white" />
      )}
    </div>
  );
}
