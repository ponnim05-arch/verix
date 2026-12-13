import type { DocumentResult, DocumentSummary, OverviewMetrics, ProcessingEvent, RecoveryHistory, ReviewEvent, ReviewItem } from "@/lib/types";

const mods = import.meta.glob("@contract/fixtures/*.json", { eager: true, import: "default" }) as Record<string, unknown>;
const get = <T,>(name: string): T => mods[Object.keys(mods).find((k) => k.endsWith(`/${name}`)) ?? ""] as T;

export const DOC_IDS = ["doc_8f21", "doc_a102", "doc_b077", "doc_c204", "doc_d310"];

/** In-memory mock backend state. Everything here is SAMPLE data. */
export const store = {
  results: new Map<string, DocumentResult>(),
  history: new Map<string, RecoveryHistory>(),
  events: new Map<string, ProcessingEvent[]>(),
  base: new Map<string, string>(), // uploaded doc id -> fixture id used for pages and events
  review: [] as ReviewItem[],
  decisions: new Map<string, ReviewEvent>(),
  nextUpload: 1,
};

export function resetStore(): void {
  store.results.clear(); store.history.clear(); store.events.clear(); store.base.clear(); store.decisions.clear(); store.nextUpload = 1;
  for (const id of DOC_IDS) {
    store.results.set(id, structuredClone(get<DocumentResult>(`result.${id}.json`)));
    store.history.set(id, structuredClone(get<RecoveryHistory>(`recovery.${id}.json`)));
    store.events.set(id, structuredClone(get<ProcessingEvent[]>(`events.${id}.json`)));
    store.base.set(id, id);
  }
  store.review = structuredClone(get<ReviewItem[]>("review.json"));
}
resetStore();

export const summaries = (): DocumentSummary[] => [...store.results.values()].map((r) => r.document).reverse();

export function overview(): OverviewMetrics {
  const docs = summaries();
  const hist = [...store.history.values()];
  return {
    totals: {
      processed: docs.length,
      needs_review: docs.filter((d) => d.counts.needs_review > 0).length,
      recovered: docs.filter((d) => d.counts.needs_review === 0 && d.counts.recovered > 0).length,
      verified: docs.filter((d) => d.counts.needs_review === 0 && d.counts.recovered === 0).length,
    },
    recovery: {
      attempts: hist.reduce((n, h) => n + h.attempts.length, 0),
      succeeded: hist.reduce((n, h) => n + h.attempts.filter((a) => a.outcome === "succeeded").length, 0),
      failed: hist.reduce((n, h) => n + h.attempts.filter((a) => a.outcome === "failed").length, 0),
    },
    recent: docs.slice(0, 5),
    is_sample: true,
  };
}

/** An upload re-uses the recovered-invoice fixture so the full click-through is demonstrable. */
export function addUpload(filename: string, category?: "invoice" | "receipt"): DocumentSummary {
  const id = `doc_up${store.nextUpload++}`;
  const baseId = category === "receipt" ? "doc_b077" : "doc_8f21";
  const res = structuredClone(store.results.get(baseId)!);
  res.document = { ...res.document, id, filename, category: category ?? res.document.category, category_source: category ? "user" : "auto", uploaded_at: new Date().toISOString() };
  res.pages = res.pages.map((p) => ({ ...p, image_url: `/api/v1/documents/${id}/pages/${p.page_no}/image` }));
  store.results.set(id, res);
  store.history.set(id, { ...structuredClone(store.history.get(baseId)!), document_id: id });
  store.events.set(id, structuredClone(store.events.get(baseId)!).map((e) => ({ ...e, document_id: id })));
  store.base.set(id, baseId);
  return res.document;
}
