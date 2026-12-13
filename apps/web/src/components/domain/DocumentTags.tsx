import { Zap } from "lucide-react";
import type { DocumentSummary } from "@/lib/types";
import { SampleBadge } from "./SampleBadge";

const FAULT_WORD: Record<string, string> = {
  blur: "Blurred", motion_blur: "Motion blur", jpeg: "Compressed", downscale: "Low resolution",
  rotation: "Rotated", low_contrast: "Low contrast", noise: "Noisy", occlusion: "Covered",
};

/** Marks sample documents (NFR-7) and states plainly when a fault was injected on purpose (TRD 15.2). */
export function DocumentTags({ d }: { d: Pick<DocumentSummary, "is_sample" | "injected_fault"> }) {
  const f = d.injected_fault;
  if (!d.is_sample && !f) return null;
  return (
    <span className="ml-2 inline-flex flex-wrap items-center gap-2">
      {d.is_sample && <SampleBadge />}
      {f && (
        <span data-testid="fault-tag" className="inline-flex h-6 items-center gap-1.5 rounded-pill bg-amber-50 px-2.5 text-[12px] font-semibold text-amber-700">
          <Zap size={14} strokeWidth={1.5} aria-hidden="true" />Fault added: {FAULT_WORD[f.fault] ?? f.fault}
        </span>
      )}
    </span>
  );
}
