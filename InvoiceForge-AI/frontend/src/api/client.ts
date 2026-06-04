const BASE = "/api/invoices";

export const invoiceFileUrl = (id: string) => `${BASE}/${id}/file`;

export interface InvoiceSummary {
  id: string;
  filename: string;
  status: string;
  uploaded_at: string;
  confidence_score: number | null;
}

export interface InvoiceDetail extends InvoiceSummary {
  error: string | null;
  data: Record<string, unknown> | null;
  review_reason: string | null;
  reviewed_at: string | null;
  validations: Array<{ rule: string; status: string; detail: string | null; created_at: string }>;
  corrections: Array<{
    attempt: number;
    reason: string | null;
    before_json: Record<string, unknown>;
    after_json: Record<string, unknown>;
    created_at: string;
  }>;
}

export async function uploadInvoice(file: File): Promise<{ document_id: string; status: string }> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/upload`, { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listInvoices(): Promise<InvoiceSummary[]> {
  const res = await fetch(BASE);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getInvoice(id: string): Promise<InvoiceDetail> {
  const res = await fetch(`${BASE}/${id}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function reviewInvoice(
  id: string,
  data: Record<string, unknown>,
  reason?: string
): Promise<InvoiceDetail> {
  const res = await fetch(`${BASE}/${id}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ data, reason }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
