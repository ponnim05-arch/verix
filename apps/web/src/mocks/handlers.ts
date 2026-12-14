import { bypass, http, HttpResponse } from "msw";
import type { ReviewEvent } from "@/lib/types";
import { addUpload, overview, store, summaries } from "./data";

const A = "/api/v1";

/** Reviewer decisions are attributed events and never relabel a field as machine-verified (TRD 12.3 #6). */
function applyReview(itemId: string, ev: ReviewEvent | null, undo: boolean): void {
  const item = store.review.find((r) => r.id === itemId);
  const field = item && store.results.get(item.document_id)?.fields.find((f) => f.key === item.field_key);
  if (!field) return;
  if (undo || !ev) { field.review = null; field.candidates = field.candidates.filter((c) => c.origin !== "reviewer"); return; }
  field.review = { decision: ev.decision, reviewer: ev.reviewer, corrected_value: ev.corrected_value ?? null, created_at: ev.created_at };
  if (ev.decision === "correct" && ev.corrected_value) field.candidates = [...field.candidates, { value_raw: ev.corrected_value, origin: "reviewer", accepted: true }];
}
function removeDocument(id: string): void {
  store.results.delete(id); store.history.delete(id); store.events.delete(id); store.base.delete(id);
  for (const item of store.review.filter((r) => r.document_id === id)) store.decisions.delete(item.id);
  store.review = store.review.filter((r) => r.document_id !== id);
}
const notFound = () => HttpResponse.json({ error: { code: "not_found", message: "Document not found" } }, { status: 404 });

export const handlers = [
  http.get(`${A}/health`, () => HttpResponse.json({ status: "ok", service: "verix-mock", dependencies: {} })),
  http.get(`${A}/overview`, () => HttpResponse.json(overview())),
  http.get(`${A}/documents`, ({ request }) => {
    const u = new URL(request.url);
    const status = u.searchParams.get("status"), category = u.searchParams.get("category"), q = u.searchParams.get("q")?.toLowerCase();
    return HttpResponse.json(summaries().filter((d) => (!status || d.status === status) && (!category || d.category === category) && (!q || d.filename.toLowerCase().includes(q))));
  }),
  http.post(`${A}/documents`, async ({ request }) => {
    const form = await request.formData();
    const category = (form.get("category") as "invoice" | "receipt" | null) ?? undefined;
    const files = form.getAll("files") as File[];
    return HttpResponse.json(files.map((f) => addUpload(f.name, category)));
  }),
  http.get(`${A}/documents/:id`, ({ params }) => { const r = store.results.get(params.id as string); return r ? HttpResponse.json(r.document) : notFound(); }),
  http.get(`${A}/documents/:id/result`, ({ params }) => { const r = store.results.get(params.id as string); return r ? HttpResponse.json(r) : notFound(); }),
  http.get(`${A}/documents/:id/recovery`, ({ params }) => { const r = store.history.get(params.id as string); return r ? HttpResponse.json(r) : notFound(); }),
  http.delete(`${A}/documents/:id`, ({ params }) => {
    const id = params.id as string;
    if (!store.results.has(id)) return notFound();
    removeDocument(id);
    return new HttpResponse(null, { status: 204 });
  }),
  http.delete(`${A}/documents`, () => {
    const ids = [...store.results.keys()];
    ids.forEach(removeDocument);
    return HttpResponse.json({ deleted: ids.length });
  }),
  http.get(`${A}/documents/:id/file`, () => HttpResponse.json({ error: { code: "not_found", message: "Sample documents have no original file." } }, { status: 404 })),
  http.get(`${A}/documents/:id/history.json`, ({ params }) => {
    const id = params.id as string, result = store.results.get(id), recovery = store.history.get(id);
    return result && recovery ? HttpResponse.json({ exported_at: new Date().toISOString(), document: result.document, result, recovery }) : notFound();
  }),
  http.post(`${A}/documents/:id/process`, ({ params }) => HttpResponse.json({ id: `job_${params.id}`, document_id: params.id, state: "running", system: "C" })),
  http.get(`${A}/documents/:id/pages/:n/image`, async ({ params }) => {
    const base = store.base.get(params.id as string);
    if (!base) return notFound();
    const svg = await (await fetch(bypass(`/samples/${base}.svg`))).text();
    return new HttpResponse(svg, { headers: { "Content-Type": "image/svg+xml" } });
  }),
  http.get(`${A}/review`, () => HttpResponse.json(store.review.filter((r) => !store.decisions.has(r.id)))),
  http.post(`${A}/review/:id/decision`, async ({ params, request }) => {
    const body = (await request.json()) as { decision: ReviewEvent["decision"]; corrected_value?: string };
    const ev: ReviewEvent = { id: `rev_evt_${store.decisions.size + 1}`, review_item_id: params.id as string, decision: body.decision,
      corrected_value: body.corrected_value ?? null, reviewer: "you", created_at: new Date().toISOString() };
    store.decisions.set(params.id as string, ev);
    applyReview(params.id as string, ev, false);
    return HttpResponse.json(ev);
  }),
  http.delete(`${A}/review/:id/decision`, ({ params }) => { store.decisions.delete(params.id as string); applyReview(params.id as string, null, true); return HttpResponse.json({ ok: true }); }),
  http.get(`${A}/reports`, () => HttpResponse.json(summaries().map((document) => ({ document, generated_at: document.uploaded_at, unresolved: document.counts.unresolved + document.counts.needs_review })))),
  http.get(`${A}/reports/:file`, ({ params }) => {
    const id = (params.file as string).replace(/\.json$/, "");
    const r = store.results.get(id);
    return r ? HttpResponse.json({ ...r, history: store.history.get(id), sample_data: true }) : notFound();
  }),
];
