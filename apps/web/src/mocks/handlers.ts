import { bypass, http, HttpResponse } from "msw";
import type { ReviewEvent } from "@/lib/types";
import { addUpload, overview, store, summaries } from "./data";

const A = "/api/v1";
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
    return HttpResponse.json(ev);
  }),
  http.delete(`${A}/review/:id/decision`, ({ params }) => { store.decisions.delete(params.id as string); return HttpResponse.json({ ok: true }); }),
  http.get(`${A}/reports`, () => HttpResponse.json(summaries().map((document) => ({ document, generated_at: document.uploaded_at, unresolved: document.counts.unresolved + document.counts.needs_review })))),
  http.get(`${A}/reports/:file`, ({ params }) => {
    const id = (params.file as string).replace(/\.json$/, "");
    const r = store.results.get(id);
    return r ? HttpResponse.json({ ...r, history: store.history.get(id), sample_data: true }) : notFound();
  }),
];
