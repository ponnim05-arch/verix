import clsx from "clsx";
import { Fragment } from "react";
import { formatLatency, formatTimeOfDay } from "@/lib/format";
import type { RecoveryAttempt, RecoveryHistory } from "@/lib/types";
import { BeforeAfter } from "./BeforeAfter";
import { StatusIcon } from "./StatusPill";

const ACTIONS: Record<string, string> = {
  R0_blind_retry: "Retry with the same settings", R1_preprocess_reocr: "Enhance image and re-read",
  R2_alt_ocr_engine: "Read with a second text engine", R3_vlm_region_reinspect: "Targeted vision read",
  R4_alt_pdf_extractor: "Use an alternate PDF extractor", R5_render_and_ocr: "Render the page and read it",
  R6_grounded_regenerate: "Re-read with source citation",
};
const CAUSES: Record<string, string> = {
  F1: "image quality", F2: "PDF text extraction", F3: "value not supported by the source", F4: "tool failure", F5: "missing context", F6: "cross-document conflict",
};
export const actionLabel = (a: string) => ACTIONS[a] ?? a;

function cause(a: RecoveryAttempt): string {
  if (!a.failure) return "";
  const s = a.failure.signals;
  const bits: string[] = [];
  if (typeof s["blur_score"] === "number") bits.push(`sharpness ${s["blur_score"].toFixed(2)}`);
  if (typeof s["ocr_conf"] === "number") bits.push(`text confidence ${s["ocr_conf"].toFixed(2)}`);
  if (typeof s["garbage_ratio"] === "number") bits.push(`garbled text ${Math.round(s["garbage_ratio"] * 100)}%`);
  return `Cause: ${CAUSES[a.failure.category] ?? a.failure.category}${bits.length ? ` (${bits.join(", ")})` : ""}`;
}

function Node({ children, tone = "ink", delay, reveal, attempt, outcome }: { children: React.ReactNode; tone?: "ink" | "red" | "dashed"; delay: number; reveal: boolean; attempt?: string; outcome?: string }) {
  return (
    <li data-attempt={attempt} data-outcome={outcome} className={clsx("relative pb-6 pl-8", reveal && "reveal-node")} style={reveal ? { animationDelay: `${delay}ms` } : undefined}>
      <span aria-hidden="true" className={clsx("absolute left-0 top-1.5 h-3 w-3 rounded-pill border-2",
        tone === "red" ? "border-red-700 bg-red-700" : tone === "dashed" ? "border-dashed border-ink-500 bg-surface" : "border-ink-900 bg-ink-900")} />
      {children}
    </li>
  );
}

interface Props { history: RecoveryHistory; labels: Record<string, string>; startedAt?: string; fieldCount: number; reveal?: boolean; filter?: "all" | "recovered" | "failed" | "unresolved"; field?: string }

/** A ledger, not a flowchart: one vertical line, nodes as filled circles (UI spec 6.5). */
export function HealingTimeline({ history, labels, startedAt, fieldCount, reveal = false, filter = "all", field }: Props) {
  const attempts = history.attempts.filter((a) => (!field || a.field_key === field) && (filter === "all" || filter === "unresolved" ? true : filter === "recovered" ? a.outcome === "succeeded" : a.outcome === "failed"));
  const unresolved = history.unresolved.filter((u) => (!field || u.field_key === field) && (filter === "all" || filter === "unresolved"));
  const shown = filter === "unresolved" ? [] : attempts;
  let i = 0;
  const d = () => (i++) * 80;
  return (
    <ol className="relative m-0 list-none p-0 before:absolute before:bottom-2 before:left-[5px] before:top-2 before:w-px before:bg-line" aria-label="Recovery ledger">
      {filter === "all" && (
        <Node reveal={reveal} delay={d()}>
          <div className="t-body-strong">Initial extraction {startedAt && <span className="num ml-2 font-normal text-text-3">{formatTimeOfDay(startedAt)}</span>}</div>
          <div className="text-text-2">{fieldCount} fields extracted. {history.errors_detected} failed checks.</div>
        </Node>
      )}
      {shown.map((a) => (
        <Fragment key={a.id}>
          <Node reveal={reveal} delay={d()} attempt={a.id} outcome={a.outcome}>
            <div className="t-body-strong">Error detected · {labels[a.field_key] ?? a.field_key}</div>
            <div className="text-text-2">{a.before?.validators.find((v) => v.status === "fail")?.detail ?? "A validator failed."}</div>
            <div className="text-[13px] text-text-3">{cause(a)}</div>
          </Node>
          <Node reveal={reveal} delay={d()} tone={a.outcome === "failed" ? "red" : "ink"}>
            <div className="flex flex-wrap items-center gap-2">
              <span className="t-body-strong">Recovery · {actionLabel(a.action)}{history.attempts.filter((x) => x.field_key === a.field_key).length > 1 || a.outcome === "failed" ? ` — ${labels[a.field_key] ?? a.field_key}` : ""}</span>
              <span className="num text-[12px] text-text-3">{formatLatency(a.latency_ms)}{a.cost_usd > 0 ? ` · $${a.cost_usd.toFixed(3)}` : ""}</span>
              {a.outcome === "failed" && <span className="inline-flex items-center gap-1 text-[12px] font-semibold text-red-700"><StatusIcon status="failed" size={14} />Failed</span>}
            </div>
            {a.outcome === "failed" && <p className="mb-2 mt-1 text-text-2">Attempt failed. The original value was kept.</p>}
            <div className="mt-2"><BeforeAfter attempt={a} /></div>
            <div className="mt-1 text-[12px] text-text-3">Policy: {a.policy ?? "n/a"}{a.started_at ? ` · ${formatTimeOfDay(a.started_at)}` : ""}</div>
          </Node>
        </Fragment>
      ))}
      {unresolved.map((u) => (
        <Node key={u.field_key} reveal={reveal} delay={d()} tone="dashed">
          <div className="t-body-strong">Unresolved · {labels[u.field_key] ?? u.field_key}</div>
          <div className="text-text-2">{u.reason}</div>
          {u.candidates.length > 0 && <div className="text-[13px] text-text-3">Needs review. Readings: {u.candidates.join(", ")}</div>}
        </Node>
      ))}
    </ol>
  );
}
