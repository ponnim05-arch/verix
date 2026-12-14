import type { DeleteAllResult, DemoFaultRequest, DocumentResult, DocumentSummary, Job, OverviewMetrics, RecoveryHistory, ReportRow, ReviewDecision, ReviewEvent, ReviewItem } from "./types";

const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message); }
}

async function ok(path: string, init?: RequestInit): Promise<Response> {
  const r = await fetch(BASE + path, init);
  if (!r.ok) {
    let msg = `Request failed (${r.status})`, code: string | undefined;
    try { const b = await r.json(); msg = b.error?.message ?? b.detail ?? msg; code = b.error?.code; } catch { /* non-JSON error body */ }
    throw new ApiError(r.status, msg, code);
  }
  return r;
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await ok(path, init);
  return (r.status === 204 ? undefined : await r.json()) as T;
}

const blob = async (path: string): Promise<Blob> => (await ok(path)).blob();

const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const api = {
  health: () => req<{ status: string }>("/health"),
  overview: () => req<OverviewMetrics>("/overview"),
  documents: (p: { status?: string; category?: string; q?: string } = {}) => {
    const qs = new URLSearchParams(Object.entries(p).filter(([, v]) => v) as [string, string][]).toString();
    return req<DocumentSummary[]>(`/documents${qs ? `?${qs}` : ""}`);
  },
  document: (id: string) => req<DocumentSummary>(`/documents/${id}`),
  result: (id: string) => req<DocumentResult>(`/documents/${id}/result`),
  recovery: (id: string) => req<RecoveryHistory>(`/documents/${id}/recovery`),
  upload: (files: File[], category?: "invoice" | "receipt") => {
    const f = new FormData();
    files.forEach((x) => f.append("files", x));
    if (category) f.append("category", category);
    f.append("auto_process", "true");
    return req<DocumentSummary[]>("/documents", { method: "POST", body: f });
  },
  process: (id: string) => req<Job>(`/documents/${id}/process`, json({})),
  review: () => req<ReviewItem[]>("/review"),
  decide: (itemId: string, decision: ReviewDecision, corrected_value?: string) => req<ReviewEvent>(`/review/${itemId}/decision`, json({ decision, corrected_value })),
  undoDecision: (itemId: string) => req<{ ok: boolean }>(`/review/${itemId}/decision`, { method: "DELETE" }),
  injectFault: (body: Partial<DemoFaultRequest> & { fault: string }) => req<DocumentSummary>("/demo/inject-fault", json(body)),
  deleteDocument: (id: string) => req<void>(`/documents/${id}`, { method: "DELETE" }),
  deleteAll: () => req<DeleteAllResult>("/documents", { method: "DELETE" }),
  originalBlob: (id: string) => blob(`/documents/${id}/file`),
  historyBlob: (id: string) => blob(`/documents/${id}/history.json`),
  reports: () => req<ReportRow[]>("/reports"),
  reportJsonUrl: (id: string) => `${BASE}/reports/${id}.json`,
  reportPdfUrl: (id: string) => `${BASE}/reports/${id}.pdf`,
};
