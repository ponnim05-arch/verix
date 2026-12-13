import clsx from "clsx";
import type { Candidate } from "@/lib/types";

export function originLabel(o: string): string {
  if (o === "initial_extraction") return "First reading";
  if (o === "reviewer") return "Entered by reviewer";
  if (o.startsWith("att_")) return "Recovery reading";
  return `Recovery ${o}`;
}

/** Stacked readings of a field: history is never hidden (FR-NI-3). */
export function CandidateList({ candidates }: { candidates: Candidate[] }) {
  if (!candidates.length) return null;
  return (
    <ul className="m-0 list-none divide-y divide-line p-0" aria-label="Candidate readings">
      {candidates.map((c, i) => (
        <li key={i} className="flex items-center justify-between gap-3 py-1.5">
          <span className="flex items-baseline gap-2">
            <span className={clsx("t-mono num", c.rejected_reason && "text-text-3 line-through")}>{c.value_raw ?? "—"}</span>
            <span className="t-caption">{originLabel(c.origin)}</span>
          </span>
          <span className="text-[12px] text-text-2">
            {c.accepted ? "Accepted" : c.rejected_reason ? `Rejected: ${c.rejected_reason}` : "Not verified"}
          </span>
        </li>
      ))}
    </ul>
  );
}
