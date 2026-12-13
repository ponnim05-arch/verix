import clsx from "clsx";
import { Check, Circle, Loader2, MinusCircle, XCircle } from "lucide-react";
import type { Stage, StageState } from "@/lib/types";

export const STAGES: { id: Stage; label: string }[] = [
  { id: "uploaded", label: "Document uploaded" }, { id: "classification", label: "Classification" },
  { id: "ocr", label: "Text recognition" }, { id: "extraction", label: "Extraction" },
  { id: "error_detection", label: "Error detection" }, { id: "recovery", label: "Recovery" },
  { id: "source_verification", label: "Source verification" },
];

export interface StageView { state: StageState; detail?: string; elapsed?: string }

function Icon({ state }: { state: StageState }) {
  const p = { size: 18, strokeWidth: 1.5, "aria-hidden": true as const };
  if (state === "done") return <Check {...p} className="text-green-700" />;
  if (state === "active") return <Loader2 {...p} className="animate-spin text-blue-600 motion-reduce:animate-none" />;
  if (state === "failed") return <XCircle {...p} className="text-red-700" />;
  if (state === "skipped") return <MinusCircle {...p} className="text-ink-500" />;
  return <Circle {...p} className="text-ink-500" />;
}

const STATE_WORD: Record<StageState, string> = { pending: "pending", active: "in progress", done: "done", skipped: "skipped", failed: "failed" };

/** No fake progress bars: progress is the stage list (UI spec 6.3). */
export function StageStepper({ stages, children }: { stages: Record<Stage, StageView>; children?: Record<string, React.ReactNode> }) {
  return (
    <ol className="m-0 list-none p-0" aria-live="polite" aria-label="Processing stages">
      {STAGES.map(({ id, label }) => {
        const s = stages[id];
        return (
          <li key={id} data-stage={id} data-state={s.state} className={clsx("rounded-sm px-3 py-2.5", s.state === "active" && "ring-1 ring-blue-600")}>
            <div className="flex items-center gap-3">
              <Icon state={s.state} />
              <span className={clsx("font-semibold", s.state === "pending" && "text-text-3")}>{label}</span>
              <span className="sr-only">{STATE_WORD[s.state]}</span>
              {s.detail && <span className="text-[13px] text-text-2">{s.detail}</span>}
              <span className="num ml-auto text-[12px] text-text-3">{s.elapsed}</span>
            </div>
            {children?.[id]}
          </li>
        );
      })}
    </ol>
  );
}
