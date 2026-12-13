import clsx from "clsx";
import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";
import { displayValue, formatMoney } from "@/lib/format";
import type { ExtractedField } from "@/lib/types";
import { CandidateList } from "./CandidateList";
import { ConfidenceMeter } from "./ConfidenceMeter";
import { StatusPill } from "./StatusPill";
import { ValidatorChip } from "./ValidatorChip";

interface Props {
  field: ExtractedField;
  selected?: boolean;
  expanded?: boolean;
  tabIndex?: number;
  onSelect?: () => void;
  onHover?: (hovering: boolean) => void;
  onSeeRecovery?: () => void;
  actions?: ReactNode;
  compact?: boolean; // line item cell: icon-only pill
}

function previousReading(f: ExtractedField): string | null {
  const c = f.candidates.find((x) => x.superseded_by_attempt && x.value_raw);
  if (!c?.value_raw) return null;
  const cur = (f.value_norm?.["currency"] as string | undefined) ?? undefined;
  return cur ? formatMoney(c.value_raw, cur) : c.value_raw;
}

export function FieldRow({ field, selected, expanded, tabIndex = 0, onSelect, onHover, onSeeRecovery, actions }: Props) {
  const missing = field.value_raw === null;
  const isAmount = !!field.value_norm?.["amount"];
  const was = field.status === "recovered" ? previousReading(field) : null;
  return (
    <li data-field-key={field.key} data-status={field.status} data-selected={selected || undefined}
      className={clsx("border-b border-line last:border-b-0", selected && "bg-blue-50")}
      onMouseEnter={() => onHover?.(true)} onMouseLeave={() => onHover?.(false)}>
      <button type="button" tabIndex={tabIndex} aria-expanded={!!expanded} onClick={onSelect}
        className="grid min-h-[44px] w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-0.5 rounded-none px-4 py-2 text-left sm:grid-cols-[minmax(110px,1fr)_minmax(0,1.4fr)_auto_auto]">
        <span className="t-caption !text-text-2">{field.label}</span>
        <span className={clsx("col-start-1 row-start-2 min-w-0 truncate sm:row-start-auto", isAmount && "num text-right", missing ? "text-text-3" : "t-body-strong", field.key === "invoice_number" && "t-mono")}>
          {displayValue(field.value_raw, field.value_norm, true)}
        </span>
        <span className="col-start-2 row-span-2 row-start-1 sm:row-auto sm:contents"><StatusPill status={field.status} /></span>
        <span className="hidden items-center gap-1 text-[12px] text-text-3 sm:flex">
          {field.source ? <span className="rounded-pill bg-sunk px-2 py-0.5">p.{field.source.page_no}</span> : <span aria-hidden="true" className="w-7" />}
          <ChevronRight size={14} strokeWidth={1.5} aria-hidden="true" className={clsx("transition-transform duration-base", expanded && "rotate-90")} />
        </span>
      </button>
      {field.review && (
        <div className="-mt-1 px-4 pb-2 text-[12px] text-text-2" data-testid="review-note">
          {field.review.decision === "correct" ? "Entered by reviewer" : field.review.decision === "accept" ? "Accepted by reviewer" : "Rejected by reviewer"}
          {field.review.corrected_value ? <> · <span className="t-mono num">{field.review.corrected_value}</span></> : null} · not machine-verified
        </div>
      )}
      {was && <div className="-mt-1 px-4 pb-2 text-[12px] text-text-3">was <s className="num">{was}</s> · <button type="button" className="font-semibold text-blue-600 underline" onClick={onSeeRecovery}>see how</button></div>}
      {expanded && (
        <div className="space-y-3 px-4 pb-4 pt-1" data-testid="field-detail">
          {field.unresolved_reason && <p className="m-0 text-text-2">{field.unresolved_reason}</p>}
          {field.validators.length > 0 && <div className="flex flex-wrap gap-1.5">{field.validators.map((v) => <ValidatorChip key={v.name} v={v} />)}</div>}
          {field.heuristic_confidence != null && <ConfidenceMeter value={field.heuristic_confidence} />}
          <CandidateList candidates={field.candidates} />
          {field.attempt_ids.length > 0 && <button type="button" className="font-semibold text-blue-600 underline" onClick={onSeeRecovery}>See recovery</button>}
          {actions}
        </div>
      )}
    </li>
  );
}
