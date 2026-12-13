import { ArrowRight } from "lucide-react";
import type { RecoveryAttempt } from "@/lib/types";
import { ValidatorChip } from "./ValidatorChip";

export function BeforeAfter({ attempt }: { attempt: RecoveryAttempt }) {
  const col = (title: string, snap: RecoveryAttempt["before"]) => (
    <div className="flex-1">
      <div className="t-caption">{title}</div>
      <div className="t-mono num mt-1 text-[15px]" data-testid={`${title.toLowerCase()}-value`}>{snap?.value_raw ?? "—"}</div>
      <div className="mt-2 flex flex-wrap gap-1.5">{snap?.validators.map((v) => <ValidatorChip key={v.name} v={v} />)}</div>
    </div>
  );
  return (
    <div className="flex items-start gap-4 rounded-sm border border-line bg-sunk p-4">
      {col("Before", attempt.before)}
      <ArrowRight size={16} strokeWidth={1.5} className="mt-5 shrink-0 text-ink-500" aria-hidden="true" />
      {col("After", attempt.after)}
    </div>
  );
}
