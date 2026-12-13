import clsx from "clsx";
import { useState } from "react";
import type { ReviewDecision, ReviewItem } from "@/lib/types";
import { Button } from "../primitives/Button";
import { Input } from "../primitives/Input";
import { EvidenceCrop } from "./EvidenceCrop";

interface Props {
  item: ReviewItem;
  focused?: boolean;
  decided?: { decision: ReviewDecision; value?: string | null; reviewer: string; time: string } | null;
  onDecide: (decision: ReviewDecision, correctedValue?: string) => void;
  onUndo?: () => void;
}

const VERB: Record<ReviewDecision, string> = { accept: "Accepted", correct: "Corrected to", reject: "Rejected" };

export function ReviewCard({ item, focused, decided, onDecide, onUndo }: Props) {
  const readings = item.candidates.filter((c) => c.value_raw);
  const [sel, setSel] = useState<number | "custom">(0);
  const [custom, setCustom] = useState("");
  if (decided) {
    return (
      <div className="panel flex items-center justify-between px-4 py-3" data-testid="review-decided">
        <span>{VERB[decided.decision]} {decided.value ? <span className="t-mono num">{decided.value}</span> : null} by {decided.reviewer}, {decided.time}</span>
        {onUndo && <Button variant="ghost" compact onClick={onUndo}>Undo</Button>}
      </div>
    );
  }
  const value = sel === "custom" ? custom.trim() : readings[sel]?.value_raw ?? "";
  return (
    <section aria-label={`${item.filename} ${item.field_label}`} data-review-id={item.id} className={clsx("panel p-4", focused && "ring-2 ring-blue-600")}>
      <h3 className="t-title mb-3 text-[15px]">{item.filename} · {item.field_label}</h3>
      <div className="flex flex-wrap gap-6">
        {item.bbox && item.image_url && item.page_width && item.page_height
          ? <EvidenceCrop imageUrl={item.image_url} bbox={item.bbox} pageWidth={item.page_width} pageHeight={item.page_height} alt={`Source region for ${item.field_label}`} />
          : <div className="flex h-24 w-[300px] items-center justify-center rounded-sm border border-dashed border-line text-text-3">Exact region unavailable. Shown at page level.</div>}
        <fieldset className="min-w-[240px] flex-1 border-0 p-0">
          <legend className="t-caption mb-2">Readings</legend>
          {readings.map((c, i) => (
            <label key={i} className="flex cursor-pointer items-center gap-3 py-1.5">
              <input type="radio" name={`r-${item.id}`} checked={sel === i} onChange={() => setSel(i)} />
              <span className="t-mono num">{c.value_raw}</span>
              <span className="t-caption">{c.origin === "initial_extraction" ? "first reading" : `recovery ${c.origin}`}</span>
              <kbd className="ml-auto rounded-sm bg-sunk px-1.5 text-[11px] text-text-3">{i + 1}</kbd>
            </label>
          ))}
          <label className="flex items-center gap-3 py-1.5">
            <input type="radio" name={`r-${item.id}`} checked={sel === "custom"} onChange={() => setSel("custom")} />
            <span>Enter a value</span>
            <Input aria-label="Enter a value" value={custom} onChange={(e) => { setCustom(e.target.value); setSel("custom"); }} className="h-8 w-40" />
          </label>
        </fieldset>
      </div>
      <p className="mb-0 mt-3 text-text-2">Why it needs review: {item.reason}</p>
      <div className="mt-4 flex justify-end gap-2">
        <Button variant="secondary" onClick={() => onDecide("reject")}>Reject</Button>
        <Button variant="secondary" disabled={sel !== "custom" || !custom.trim()} onClick={() => onDecide("correct", value)}>Correct</Button>
        <Button variant="primary" disabled={sel === "custom" || !value} onClick={() => onDecide("accept", value)}>Accept</Button>
      </div>
    </section>
  );
}
