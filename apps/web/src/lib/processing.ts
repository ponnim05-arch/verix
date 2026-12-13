import { useEffect, useReducer, useState } from "react";
import { formatDuration } from "./format";
import { subscribeEvents, type ConnState } from "./sse";
import type { Bbox, ProcessingEvent, RecoveryAttempt, Stage } from "./types";
import { STAGES, type StageView } from "@/components/domain/StageStepper";

export interface RecoveryView { attemptId: string; fieldKey: string; action: string; done: boolean; outcome?: string; before?: string | null; after?: string | null }
export interface ProcState {
  stages: Record<Stage, StageView>;
  boxes: { key: string; label: string; bbox: Bbox; page: number }[];
  recoveries: RecoveryView[];
  start?: number;
  summary?: string;
  counts?: { verified: number; recovered: number; needs_review: number };
  failed?: { stage: string };
  statuses: Record<string, string>;
}

const initial = (): ProcState => ({
  stages: Object.fromEntries(STAGES.map((s) => [s.id, { state: "pending" } as StageView])) as Record<Stage, StageView>,
  boxes: [], recoveries: [], statuses: {},
});

export function reduce(s: ProcState, e: ProcessingEvent): ProcState {
  const start = s.start ?? Date.parse(e.ts);
  const off = formatDuration(Date.parse(e.ts) - start);
  const next: ProcState = { ...s, start };
  const d = e.data as Record<string, unknown> | null | undefined;
  switch (e.type) {
    case "stage_changed":
      // Stages the stepper does not show (e.g. "report") are ignored rather than crashing the reducer.
      if (e.stage && e.state && e.stage in s.stages) {
        next.stages = { ...s.stages, [e.stage]: { state: e.state, detail: e.detail ?? undefined, elapsed: e.state === "pending" || e.state === "active" ? s.stages[e.stage].elapsed : off } };
        if (e.state === "failed") next.failed = { stage: e.stage };
      }
      break;
    case "field_extracted":
      if (d && Array.isArray(d["bbox"])) next.boxes = [...s.boxes, { key: String(d["key"]), label: e.detail ?? String(d["key"]), bbox: d["bbox"] as Bbox, page: Number(d["page_no"] ?? 1) }];
      break;
    case "recovery_started":
      next.recoveries = [...s.recoveries, { attemptId: String(d?.["attempt_id"]), fieldKey: String(d?.["field_key"]), action: String(d?.["action"]), done: false }];
      break;
    case "recovery_finished":
      next.recoveries = s.recoveries.map((r) => r.attemptId === d?.["attempt_id"] ? { ...r, done: true, outcome: String(d?.["outcome"]), before: d?.["before"] as string | null, after: d?.["after"] as string | null } : r);
      break;
    case "job_finished":
      next.summary = e.detail ?? undefined;
      next.counts = d?.["counts"] as ProcState["counts"];
      break;
    case "job_failed":
      // An interrupted job (e.g. the API restarted) has no stage of its own: name the one that was running.
      next.failed = { stage: e.stage ?? Object.entries(s.stages).find(([, v]) => v.state === "active")?.[0] ?? "processing" };
      break;
    default:
  }
  return next;
}

export function useProcessing(docId: string, speed = 1) {
  const [state, dispatch] = useReducer(reduce, undefined, initial);
  const [conn, setConn] = useState<ConnState>("connected");
  useEffect(() => subscribeEvents(docId, dispatch, setConn, speed), [docId, speed]);
  return { state, conn };
}

export const toAttempt = (r: RecoveryView): RecoveryAttempt => ({
  id: r.attemptId, field_key: r.fieldKey, action: r.action, outcome: (r.outcome as RecoveryAttempt["outcome"]) ?? "inconclusive", params: {},
  cost_usd: 0, latency_ms: 0,
  before: { value_raw: r.before ?? null, validators: [] }, after: { value_raw: r.after ?? null, validators: [] },
});
