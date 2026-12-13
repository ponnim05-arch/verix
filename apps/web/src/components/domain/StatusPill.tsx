import clsx from "clsx";
import { AlertTriangle, CheckCircle2, Circle, CircleDashed, Loader2, Wrench, XCircle } from "lucide-react";
import type { FieldStatus } from "@/lib/types";
import { Tooltip } from "../primitives/Tooltip";

export type PillStatus = FieldStatus | "failed" | "processing";

export const STATUS_LABEL: Record<PillStatus, string> = {
  verified: "Verified", recovered: "Recovered", needs_review: "Needs review", unresolved: "Not found", unverified: "Not yet checked", failed: "Failed", processing: "Processing",
};

const tone: Record<PillStatus, string> = {
  verified: "bg-green-50 text-green-700", recovered: "bg-green-50 text-green-700",
  needs_review: "bg-amber-50 text-amber-700", unresolved: "bg-transparent text-ink-500 border border-dashed border-line",
  unverified: "bg-transparent text-ink-500 border border-line",
  failed: "bg-red-50 text-red-700",
  processing: "bg-blue-50 text-blue-700",
};

/** The Recovered mark: check in circle with a small repair mark (UI spec 3.1). */
function RecoveredIcon({ size }: { size: number }) {
  return (
    <span className="relative inline-flex" aria-hidden="true">
      <CheckCircle2 size={size} strokeWidth={1.5} />
      <Wrench size={size * 0.55} strokeWidth={2} className="absolute -bottom-1 -right-1.5 rounded-pill bg-green-50" />
    </span>
  );
}

export function StatusIcon({ status, size = 16 }: { status: PillStatus; size?: number }) {
  switch (status) {
    case "verified": return <CheckCircle2 size={size} strokeWidth={1.5} aria-hidden="true" />;
    case "recovered": return <RecoveredIcon size={size} />;
    case "needs_review": return <AlertTriangle size={size} strokeWidth={1.5} aria-hidden="true" />;
    case "unresolved": return <CircleDashed size={size} strokeWidth={1.5} aria-hidden="true" />;
    case "unverified": return <Circle size={size} strokeWidth={1.5} aria-hidden="true" />;
    case "processing": return <Loader2 size={size} strokeWidth={1.5} aria-hidden="true" className="motion-safe:animate-spin" />;
    case "failed": return <XCircle size={size} strokeWidth={1.5} aria-hidden="true" />;
  }
}

/** Icon + word + colour; never colour alone. `iconOnly` keeps the word in a tooltip and aria-label. */
export function StatusPill({ status, iconOnly }: { status: PillStatus; iconOnly?: boolean }) {
  const label = STATUS_LABEL[status];
  const pill = (
    <span role="img" aria-label={label} data-status={status}
      className={clsx("inline-flex h-6 items-center gap-1.5 rounded-pill text-[12px] font-semibold", iconOnly ? "w-6 justify-center" : "px-2.5", tone[status])}>
      <StatusIcon status={status} size={14} />
      {!iconOnly && <span>{label}</span>}
    </span>
  );
  return iconOnly ? <Tooltip content={label}>{pill}</Tooltip> : pill;
}
