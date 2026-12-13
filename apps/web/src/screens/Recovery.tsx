import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { HealingTimeline } from "@/components/domain/HealingTimeline";
import { PageHeader } from "@/components/layout/PageHeader";
import { Segmented, Select, Skeleton } from "@/components/primitives";
import { safeFilename } from "@/lib/format";
import { useRecovery, useResult } from "@/lib/hooks";

type F = "all" | "recovered" | "failed" | "unresolved";

export function Recovery() {
  const { id = "" } = useParams();
  const [sp] = useSearchParams();
  const nav = useNavigate();
  const hist = useRecovery(id), res = useResult(id);
  const [filter, setFilter] = useState<F>("all");
  const [field, setField] = useState(sp.get("field") ?? "");
  // The reveal plays on first open only and never under reduced motion (UI spec 6.5).
  const seenKey = `verix.recovery.seen.${id}`;
  const [reveal] = useState(() => !sessionStorage.getItem(seenKey) && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  if (reveal) sessionStorage.setItem(seenKey, "1");

  if (hist.isLoading || res.isLoading) return <><PageHeader title="Recovery history" /><Skeleton className="h-80 w-full" /></>;
  if (!hist.data || !res.data) return <><PageHeader title="Recovery history" /><p role="alert" className="text-red-700">Document not found.</p></>;
  const h = hist.data;
  const labels = Object.fromEntries(res.data.fields.map((f) => [f.key, f.label]));
  const recovered = h.attempts.filter((a) => a.outcome === "succeeded").length;
  const fieldsInHistory = [...new Set([...h.attempts.map((a) => a.field_key), ...h.unresolved.map((u) => u.field_key)])];
  const first = h.attempts[0];

  return (
    <>
      <PageHeader title={<>Recovery history<span className="block text-[18px] text-text-3 sm:ml-3 sm:inline"><span className="hidden sm:inline">· </span>{safeFilename(res.data.document.filename)}</span></>}
        subtitle={h.attempts.length === 0 && h.unresolved.length === 0 ? undefined : `${h.errors_detected} errors detected · ${recovered} recovered · ${h.unresolved.length} unresolved`} />
      {h.attempts.length === 0 && h.unresolved.length === 0 ? (
        <div className="panel p-8 text-center"><p className="m-0 text-text-2">No errors were detected, so no recovery was needed.</p>
          <Link className="mt-3 inline-block font-semibold text-blue-600 underline" to={`/documents/${id}/results`}>Back to results</Link></div>
      ) : (
        <>
          {h.unresolved.length > 0 && (
            <div role="status" className="mb-6 flex items-center justify-between rounded-sm bg-amber-50 px-4 py-3 text-amber-700" data-testid="unresolved-strip">
              <span>{h.unresolved.length} unresolved: {h.unresolved.map((u) => labels[u.field_key] ?? u.field_key).join(", ")}</span>
              <Link className="font-semibold underline" to="/review">Open in review queue</Link>
            </div>
          )}
          <div className="mb-6 flex flex-wrap items-center gap-3">
            <Segmented label="Filter attempts" value={filter} onChange={setFilter} options={[{ value: "all", label: "All" }, { value: "recovered", label: "Recovered" }, { value: "failed", label: "Failed" }, { value: "unresolved", label: "Unresolved" }]} />
            {fieldsInHistory.length > 1 && (
              <Select aria-label="Field" value={field} onChange={(e) => setField(e.target.value)}>
                <option value="">All fields</option>{fieldsInHistory.map((k) => <option key={k} value={k}>{labels[k] ?? k}</option>)}
              </Select>
            )}
          </div>
          <div className="panel max-w-[820px] p-6">
            <HealingTimeline history={h} labels={labels} startedAt={first?.started_at ?? undefined} fieldCount={res.data.document.counts.fields} reveal={reveal} filter={filter} field={field || undefined} />
          </div>
          {first && <p className="mt-4"><button type="button" className="font-semibold text-blue-600 underline" onClick={() => nav(`/documents/${id}/results?field=${first.field_key}`)}>Show on document</button></p>}
        </>
      )}
    </>
  );
}
