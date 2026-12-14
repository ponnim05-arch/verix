import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Download } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ConfirmDelete } from "@/components/domain/ConfirmDelete";
import { EvidenceFrame, type Region } from "@/components/domain/EvidenceFrame";
import { EvidenceLink } from "@/components/domain/EvidenceLink";
import { FieldRow } from "@/components/domain/FieldRow";
import { InlineReview } from "@/components/domain/InlineReview";
import { StatusPill } from "@/components/domain/StatusPill";
import { DocumentTags } from "@/components/domain/DocumentTags";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, Input, Popover, PopoverClose, Segmented, Skeleton, useToasts } from "@/components/primitives";
import { api } from "@/lib/api";
import { reportName, resultToCsv, saveBlob } from "@/lib/download";
import { resultToPdf } from "@/lib/pdf";
import { displayValue, formatMoney, safeFilename } from "@/lib/format";
import { useEvidenceSelection } from "@/lib/evidence";
import { useDeleteDocument, useResult, useReview } from "@/lib/hooks";
import { IS_MOCK } from "@/lib/mode";
import type { ExtractedField, ReviewDecision } from "@/lib/types";

const GROUPS: { id: string; label: string }[] = [{ id: "parties", label: "Parties" }, { id: "document", label: "Document" }, { id: "totals", label: "Totals" }];
type Filter = "all" | "needs_review" | "recovered";
const FILTERS: { value: Filter; label: string }[] = [{ value: "all", label: "All" }, { value: "needs_review", label: "Needs review" }, { value: "recovered", label: "Recovered" }];
const cellKey = (row: number, k: string) => `item${row}:${k}`;

export function Results() {
  const { id = "" } = useParams();
  const [sp, setSp] = useSearchParams();
  const nav = useNavigate();
  const qc = useQueryClient();
  const push = useToasts((s) => s.push);
  const { data: res, isLoading, isError } = useResult(id);
  const review = useReview();
  const [deleteOpen, setDeleteOpen] = useState(false);
  const del = useDeleteDocument();
  const { selected, hovered, select, setHovered } = useEvidenceSelection();
  const [filter, setFilter] = useState<Filter>("all");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [tab, setTab] = useState<"document" | "fields">("fields");
  const [split, setSplit] = useState(52);
  const [itemsOpen, setItemsOpen] = useState(true);
  const root = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLUListElement>(null);

  useEffect(() => { select(sp.get("field")); setHovered(null); return () => { select(null); setHovered(null); }; }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  const decide = useMutation({
    mutationFn: ({ itemId, d, v }: { itemId: string; d: ReviewDecision; v?: string }) => api.decide(itemId, d, v),
    onSuccess: () => { void qc.invalidateQueries(); push("Decision saved"); },
  });

  const all = useMemo(() => {
    if (!res) return [] as { key: string; field: ExtractedField; label: string }[];
    return [
      ...res.fields.map((f) => ({ key: f.key, field: f, label: f.label })),
      ...res.line_items.flatMap((li) => Object.entries(li.cells).map(([k, f]) => ({ key: cellKey(li.row, k), field: f, label: `Item ${li.row} ${f.label}` }))),
    ];
  }, [res]);

  const regions: Region[] = useMemo(() => all.map(({ key, field, label }) => {
    const cur = (field.value_norm?.["currency"] as string | undefined);
    const prev = field.status === "recovered" ? field.candidates.find((c) => c.superseded_by_attempt)?.value_raw : null;
    return {
      key, label, text: displayValue(field.value_raw, field.value_norm, true), bbox: (field.source?.bbox ?? null) as Region["bbox"], page: field.source?.page_no ?? 1,
      tags: prev && field.value_raw ? { before: cur ? formatMoney(prev, cur) : prev, after: displayValue(field.value_raw, field.value_norm, true) } : undefined,
    };
  }), [all]);

  const matches = useCallback((f: ExtractedField) => (filter === "all" || f.status === filter) &&
    (!q || `${f.label} ${f.value_raw ?? ""}`.toLowerCase().includes(q.toLowerCase())), [filter, q]);

  const visibleKeys = useMemo(() => [
    // Same order as displayed: group by group, then line items.
    ...GROUPS.flatMap((g) => res?.fields.filter((f) => f.group === g.id && matches(f)).map((f) => f.key) ?? []),
    ...(itemsOpen ? res?.line_items.flatMap((li) => Object.entries(li.cells).filter(([, f]) => matches(f)).map(([k]) => cellKey(li.row, k))) ?? [] : []),
  ], [res, matches, itemsOpen]);

  const choose = useCallback((key: string | null) => {
    select(key);
    const next = new URLSearchParams(sp);
    if (key && !key.includes(":")) next.set("field", key); else next.delete("field");
    setSp(next, { replace: true });
    if (key) { const r = regions.find((x) => x.key === key); if (r?.bbox || r) setPage(r?.page ?? 1); }
  }, [select, sp, setSp, regions]);

  // Region -> row: bring the row into view in the list.
  useEffect(() => {
    if (selected) root.current?.querySelector(`[data-field-key="${CSS.escape(selected)}"], [data-cell-key="${CSS.escape(selected)}"]`)?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  function onKeyDown(e: React.KeyboardEvent) {
    const tag = (e.target as HTMLElement).tagName;
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
    const i = selected ? visibleKeys.indexOf(selected) : -1;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const n = visibleKeys[e.key === "ArrowDown" ? Math.min(i + 1, visibleKeys.length - 1) : Math.max(i - 1, 0)];
      if (n) { choose(n); requestAnimationFrame(() => root.current?.querySelector<HTMLElement>(`[data-field-key="${CSS.escape(n)}"] button, [data-cell-key="${CSS.escape(n)}"]`)?.focus()); }
    } else if (e.key === "ArrowRight" && res) setPage((p) => Math.min(p + 1, res.pages.length));
    else if (e.key === "ArrowLeft") setPage((p) => Math.max(p - 1, 1));
    else if (e.key === "Escape") choose(null);
  }

  const itemFor = (key: string) => review.data?.find((r) => r.document_id === id && r.field_key === key);
  const inlineActions = (f: ExtractedField) => {
    const item = itemFor(f.key);
    if (f.status !== "needs_review" || !item || f.review) return undefined;
    return <InlineReview candidates={f.candidates} onDecide={(d, v) => decide.mutate({ itemId: item.id, d, v })} />;
  };

  async function saveFile(kind: "original" | "history") {
    if (!res) return;
    try {
      if (kind === "original") saveBlob(await api.originalBlob(id), res.document.filename);
      else saveBlob(await api.historyBlob(id), reportName(res.document.filename, "history.json"));
      push(kind === "original" ? "Original downloaded" : "History exported");
    } catch (e) { push(e instanceof Error && e.message ? e.message : "The file could not be saved. Try again."); }
  }

  async function download(kind: "json" | "pdf" | "csv") {
    if (!res) return;
    try {
      if (kind === "csv") saveBlob(new Blob([resultToCsv(res)], { type: "text/csv" }), reportName(res.document.filename, "csv"));
      else if (kind === "pdf" && IS_MOCK) saveBlob(resultToPdf(res, { sample: true }), reportName(res.document.filename, "pdf"));
      else {
        const r = await fetch(kind === "json" ? api.reportJsonUrl(id) : api.reportPdfUrl(id));
        if (!r.ok) throw new Error("failed");
        saveBlob(await r.blob(), reportName(res.document.filename, kind));
      }
      push("Report downloaded");
    } catch { push("The report could not be created. Try again."); }
  }

  if (isLoading) return <><PageHeader title="Extraction results" /><div className="grid gap-6 lg:grid-cols-2"><Skeleton className="h-[560px]" /><Skeleton className="h-[560px]" /></div></>;
  if (isError || !res) return <><PageHeader title="Extraction results" /><p role="alert" className="text-red-700">Document not found. Open the Documents list to pick another.</p></>;

  const c = res.document.counts;
  const hardToRead = c.fields > 0 && c.needs_review / c.fields >= 0.5;
  const page1 = res.pages.find((p) => p.page_no === page) ?? res.pages[0]!;
  const selectedField = all.find((a) => a.key === selected)?.field;

  return (
    <div onKeyDown={onKeyDown}>
      <PageHeader
        title={<>Extraction results<span className="block text-[18px] text-text-3 sm:ml-3 sm:inline"><span className="hidden sm:inline">· </span>{safeFilename(res.document.filename)}</span></>}
        subtitle={`${c.verified} verified · ${c.recovered} recovered · ${c.needs_review} needs review${c.unverified ? ` · ${c.unverified} not yet checked` : ""}`}
        actions={<>
          <DocumentTags d={res.document} />
          <span className="rounded-pill bg-sunk px-3 py-1 text-[12px] font-semibold capitalize">{res.document.category}</span>
          <Button onClick={() => nav(`/documents/${id}/recovery`)}>Recovery history</Button>
          <Popover trigger={<Button><Download size={16} strokeWidth={1.5} />Download</Button>}>
            {(["json", "pdf", "csv"] as const).map((k) => <PopoverClose key={k} asChild><button type="button" className="block w-full rounded-sm px-3 py-2 text-left hover:bg-sunk" onClick={() => void download(k)}>{k.toUpperCase()}</button></PopoverClose>)}
            <PopoverClose asChild><button type="button" className="block w-full rounded-sm px-3 py-2 text-left hover:bg-sunk" onClick={() => void saveFile("history")}>History (JSON)</button></PopoverClose>
            <PopoverClose asChild><button type="button" disabled={IS_MOCK} title={IS_MOCK ? "Sample documents have no original file" : undefined} className="block w-full rounded-sm px-3 py-2 text-left hover:bg-sunk disabled:cursor-not-allowed disabled:opacity-50" onClick={() => void saveFile("original")}>Original file</button></PopoverClose>
          </Popover>
          <Button variant="destructive" disabled={res.document.processing} title={res.document.processing ? "Wait for processing to finish" : undefined} onClick={() => setDeleteOpen(true)}>Delete document</Button>
        </>}
      />
      {hardToRead && <div role="status" className="mb-4 flex items-center justify-between rounded-sm bg-amber-50 px-4 py-3 text-amber-700">This document is hard to read. Most values need review.<Link className="font-semibold underline" to="/review">Open review queue</Link></div>}
      <div className="mb-4 lg:hidden"><Segmented label="View" value={tab} onChange={setTab} options={[{ value: "document", label: "Document" }, { value: "fields", label: "Fields" }]} /></div>
      <div ref={root} className="relative grid gap-6 lg:h-[calc(100vh-240px)] lg:min-h-[520px]" style={{ gridTemplateColumns: undefined }} data-testid="split">
        <style>{`@media (min-width: 1024px){[data-testid="split"]{grid-template-columns:${split}fr 12px ${100 - split}fr;gap:0}}`}</style>
        <div className={clsx("min-h-[420px] min-w-0 lg:pr-3", tab === "fields" && "hidden lg:block")}>
          <EvidenceFrame imageUrl={page1.image_url} imageAlt={`Page ${page1.page_no} of ${res.document.filename}`} page={page1.page_no} pageCount={res.pages.length} onPage={setPage}
            regions={regions} selected={selected} hovered={hovered} onSelect={choose} onHover={setHovered} />
        </div>
        <div role="separator" aria-orientation="vertical" aria-label="Resize panes" aria-valuenow={split} tabIndex={0} className="hidden cursor-col-resize items-center justify-center lg:flex"
          onKeyDown={(e) => { if (e.key === "ArrowLeft") setSplit((s) => Math.max(35, s - 2)); if (e.key === "ArrowRight") setSplit((s) => Math.min(65, s + 2)); }}
          onPointerDown={(e) => { const box = root.current!.getBoundingClientRect(); const mv = (ev: PointerEvent) => setSplit(Math.min(65, Math.max(35, ((ev.clientX - box.left) / box.width) * 100))); const up = () => { window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); }; window.addEventListener("pointermove", mv); window.addEventListener("pointerup", up); e.preventDefault(); }}>
          <span className="h-10 w-1 rounded-pill bg-line" />
        </div>
        <section aria-label="Fields" data-pane="fields" className={clsx("flex min-h-0 min-w-0 flex-col", tab === "document" && "hidden lg:flex")}>
          <div className="mb-3 flex flex-wrap items-center gap-3">
            <Segmented label="Filter fields" value={filter} onChange={setFilter} options={FILTERS} />
            <Input aria-label="Search fields" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} className="ml-auto w-40" />
          </div>
          <div className="panel min-h-0 flex-1 overflow-y-auto" data-pane="fields-scroll">
            {GROUPS.map((g) => {
              const fs = res.fields.filter((f) => f.group === g.id && matches(f));
              if (!fs.length) return null;
              return (
                <div key={g.id}>
                  <h3 className="t-title border-b border-line px-4 py-3 text-[15px]">{g.label}</h3>
                  <ul ref={g.id === "parties" ? list : undefined} className="m-0 list-none p-0">
                    {fs.map((f) => (
                      <FieldRow key={f.key} field={f} selected={selected === f.key} expanded={selected === f.key}
                        tabIndex={selected === f.key || (!selected && f.key === visibleKeys[0]) ? 0 : -1}
                        onSelect={() => choose(selected === f.key ? null : f.key)} onHover={(h) => setHovered(h ? f.key : null)}
                        onSeeRecovery={() => nav(`/documents/${id}/recovery?field=${f.key}`)} actions={selected === f.key ? inlineActions(f) : undefined} />
                    ))}
                  </ul>
                </div>
              );
            })}
            {res.line_items.length > 0 && (
              <div>
                <h3 className="t-title flex items-center justify-between border-b border-line px-4 py-3 text-[15px]">Line items ({res.line_items.length})
                  <Button variant="ghost" compact onClick={() => setItemsOpen((o) => !o)}>{itemsOpen ? "Collapse" : "Expand"}</Button></h3>
                {itemsOpen && (
                  <table className="w-full border-collapse" aria-label="Line items">
                    <thead><tr className="bg-sunk"><th className="t-caption px-4 py-2 text-left font-medium">Description</th><th className="t-caption px-2 text-right font-medium">Qty</th><th className="t-caption px-2 text-right font-medium">Unit price</th><th className="t-caption px-4 text-right font-medium">Amount</th></tr></thead>
                    <tbody>
                      {res.line_items.map((li) => (
                        <tr key={li.row} className="h-11 border-t border-line">
                          {(["description", "qty", "unit_price", "amount"] as const).map((k) => {
                            const f = li.cells[k];
                            const key = cellKey(li.row, k);
                            return (
                              <td key={k} className={clsx(k === "description" ? "px-4 text-left" : "num px-2 text-right", k === "amount" && "pr-4", selected === key && "bg-blue-50")}>
                                {f ? (
                                  <button type="button" data-cell-key={key} onMouseEnter={() => setHovered(key)} onMouseLeave={() => setHovered(null)} onClick={() => choose(selected === key ? null : key)}
                                    tabIndex={selected === key ? 0 : -1} className="inline-flex items-center gap-2 rounded-sm px-1">
                                    {f.status !== "verified" && <StatusPill status={f.status} iconOnly />}{f.value_raw ?? "—"}
                                  </button>
                                ) : "—"}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
            {visibleKeys.length === 0 && <p className="m-0 p-6 text-text-2">No fields match this filter.</p>}
          </div>
          <div aria-live="polite" className="sr-only">{selectedField ? `${selectedField.label} selected` : ""}</div>
        </section>
        <EvidenceLink container={root as React.RefObject<HTMLElement>} selected={selected} />
      </div>
      <ConfirmDelete open={deleteOpen} onOpenChange={setDeleteOpen} busy={del.isPending}
        title="Delete this document?" confirmLabel="Delete document"
        body={<>This permanently removes <strong>{safeFilename(res.document.filename)}</strong>, its extracted values and its history. This cannot be undone.</>}
        onConfirm={() => del.mutate(id, {
          onSuccess: () => { setDeleteOpen(false); push("Document deleted"); nav("/documents"); },
          onError: (e) => { setDeleteOpen(false); push(e instanceof Error && e.message ? e.message : "The document could not be deleted. Try again."); },
        })} />
    </div>
  );
}
