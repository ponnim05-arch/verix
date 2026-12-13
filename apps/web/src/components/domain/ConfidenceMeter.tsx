import { Tooltip } from "../primitives/Tooltip";

/** Heuristic score, never a probability (UI spec 2). */
export function ConfidenceMeter({ value }: { value: number | null | undefined }) {
  const pct = value == null ? 0 : Math.round(value * 100);
  return (
    <Tooltip content="A heuristic score from the extraction tools. It is not a probability.">
      <span className="inline-flex items-center gap-2" data-testid="confidence">
        <span className="t-caption">Confidence score</span>
        <span className="h-1 w-16 overflow-hidden rounded-pill bg-sunk" aria-hidden="true">
          <span className="block h-full bg-ink-500" style={{ width: `${pct}%` }} />
        </span>
        <span className="num text-[12px] text-text-2">{value == null ? "—" : value.toFixed(2)}</span>
      </span>
    </Tooltip>
  );
}
