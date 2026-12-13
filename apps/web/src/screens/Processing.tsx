import { useMutation } from "@tanstack/react-query";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { BeforeAfter } from "@/components/domain/BeforeAfter";
import { actionLabel } from "@/components/domain/HealingTimeline";
import { STAGES, StageStepper } from "@/components/domain/StageStepper";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/primitives";
import { api } from "@/lib/api";
import { safeFilename } from "@/lib/format";
import { useDocuments } from "@/lib/hooks";
import { toAttempt, useProcessing } from "@/lib/processing";

export function Processing() {
  const { id = "" } = useParams();
  const [sp] = useSearchParams();
  const nav = useNavigate();
  const { state, conn } = useProcessing(id, Number(sp.get("speed")) || 1);
  const doc = useDocuments().data?.find((d) => d.id === id);
  const retry = useMutation({ mutationFn: () => api.process(id), onSuccess: () => window.location.reload() });
  const labels = Object.fromEntries(state.boxes.map((b) => [b.key, b.label]));
  const done = !!state.summary;

  const recoveryCard = state.recoveries.length > 0 && (
    <div className="mt-3 space-y-3 pl-8" data-testid="recovery-inline">
      {state.recoveries.map((r) => (
        <div key={r.attemptId} className="rounded-sm border border-line bg-surface p-3">
          <div className="mb-2 flex items-center justify-between text-[13px]"><span className="t-body-strong">{labels[r.fieldKey] ?? r.fieldKey}</span><span className="text-text-2">{actionLabel(r.action)}</span></div>
          {r.done ? <BeforeAfter attempt={toAttempt(r)} /> : <div className="text-text-2" role="status">Re-reading the region…</div>}
        </div>
      ))}
      <Link className="font-semibold text-blue-600 underline" to={`/documents/${id}/recovery`}>Open recovery history</Link>
    </div>
  );

  return (
    <>
      <PageHeader title={`Processing ${safeFilename(doc?.filename ?? id)}`} subtitle={doc ? `${doc.category === "invoice" ? "Invoice" : "Receipt"} · ${doc.page_count} page${doc.page_count === 1 ? "" : "s"}` : undefined} />
      {conn === "reconnecting" && <div role="alert" className="mb-4 rounded-sm bg-amber-50 px-4 py-2 text-amber-700">Connection lost. VERIX will keep retrying.</div>}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <section aria-label="Document" className="panel p-4">
          <h2 className="t-caption mb-2">Document</h2>
          <div className="relative mx-auto max-w-[520px] overflow-hidden rounded-sm border border-line bg-sunk">
            <img src={`/api/v1/documents/${id}/pages/1/image`} alt={`First page of ${doc?.filename ?? "document"}`} className="block w-full" />
            {state.boxes.map((b) => (
              <div key={b.key} data-testid="region" className="draw-in pointer-events-none absolute rounded-[2px] border border-blue-600"
                style={{ left: `${b.bbox[0] * 100}%`, top: `${b.bbox[1] * 100}%`, width: `${(b.bbox[2] - b.bbox[0]) * 100}%`, height: `${(b.bbox[3] - b.bbox[1]) * 100}%` }} />
            ))}
          </div>
        </section>
        <section aria-label="Progress" className="panel p-4">
          <StageStepper stages={state.stages} children={{ recovery: recoveryCard || undefined }} />
          {state.failed && (
            <div role="alert" className="mt-4 rounded-sm bg-red-50 p-4 text-red-700">
              <p className="m-0 mb-3">Processing stopped at {STAGES.find((x) => x.id === state.failed?.stage)?.label.toLowerCase() ?? state.failed.stage}. Your file is safe. Try again, or open the log.</p>
              <div className="flex gap-2"><Button variant="primary" onClick={() => retry.mutate()}>Try again</Button><Button>Open log</Button></div>
            </div>
          )}
          {done && (
            <div role="status" className="mt-4 flex items-center justify-between gap-4 rounded-sm bg-green-50 p-4 text-green-700" data-testid="completion-banner">
              <span className="font-semibold">{state.summary}</span>
              <Button variant="primary" onClick={() => nav(`/documents/${id}/results`)}>View results</Button>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
