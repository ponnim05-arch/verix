import { useState } from "react";
import type { Candidate, ReviewDecision } from "@/lib/types";
import { Button } from "../primitives/Button";
import { Input } from "../primitives/Input";

/** Accept / Correct / Reject inline on a Needs review row (same actions as the queue). */
export function InlineReview({ candidates, onDecide }: { candidates: Candidate[]; onDecide: (d: ReviewDecision, v?: string) => void }) {
  const readings = candidates.filter((c) => c.value_raw);
  const [pick, setPick] = useState(0);
  const [custom, setCustom] = useState("");
  const [editing, setEditing] = useState(false);
  return (
    <div className="space-y-2 rounded-sm border border-line bg-surface p-3" data-testid="inline-review">
      {readings.length > 1 && (
        <fieldset className="m-0 flex flex-wrap gap-4 border-0 p-0">
          <legend className="sr-only">Choose a reading</legend>
          {readings.map((c, i) => <label key={i} className="flex items-center gap-2"><input type="radio" name="inline-pick" checked={pick === i} onChange={() => setPick(i)} /><span className="t-mono num">{c.value_raw}</span></label>)}
        </fieldset>
      )}
      {editing && <Input aria-label="Enter a value" value={custom} onChange={(e) => setCustom(e.target.value)} className="h-8 w-48" />}
      <div className="flex gap-2">
        <Button compact variant="secondary" onClick={() => onDecide("reject")}>Reject</Button>
        <Button compact variant="secondary" onClick={() => (editing && custom.trim() ? onDecide("correct", custom.trim()) : setEditing(true))}>Correct</Button>
        <Button compact variant="primary" disabled={editing || !readings[pick]?.value_raw} onClick={() => onDecide("accept", readings[pick]?.value_raw ?? undefined)}>Accept</Button>
      </div>
    </div>
  );
}
