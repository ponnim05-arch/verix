import clsx from "clsx";
import { Check, Minus, X } from "lucide-react";
import type { ValidatorResult } from "@/lib/types";
import { Tooltip } from "../primitives/Tooltip";

const NAMES: Record<string, string> = { schema: "Schema", arithmetic: "Arithmetic", grounding: "Source", crossengine: "Engines agree", gstin: "GSTIN", gst_consistency: "GST" };

export function ValidatorChip({ v }: { v: ValidatorResult }) {
  const Icon = v.status === "pass" ? Check : v.status === "fail" ? X : Minus;
  const word = v.status === "pass" ? "passed" : v.status === "fail" ? "failed" : "not applicable";
  const name = NAMES[v.name] ?? v.name;
  const chip = (
    <span aria-label={`${name} ${word}`} data-validator={v.name} data-status={v.status}
      className={clsx("inline-flex h-6 items-center gap-1 rounded-pill border border-line px-2 text-[12px] font-semibold",
        v.status === "pass" && "text-green-700", v.status === "fail" && "text-red-700", v.status === "na" && "text-ink-500")}>
      <Icon size={12} strokeWidth={2} aria-hidden="true" />{name}
    </span>
  );
  return v.detail ? <Tooltip content={v.detail}>{chip}</Tooltip> : chip;
}
