import { FlaskConical } from "lucide-react";
import { Tooltip } from "../primitives/Tooltip";

/** NFR-7: mock and sample data are always marked. */
export function SampleBadge() {
  return (
    <Tooltip content="These documents and results are examples. They were not produced by a live run.">
      <span data-testid="sample-badge" tabIndex={0} className="inline-flex h-6 items-center gap-1.5 rounded-pill bg-blue-50 px-2.5 text-[12px] font-semibold text-blue-700">
        <FlaskConical size={14} strokeWidth={1.5} aria-hidden="true" />Sample data
      </span>
    </Tooltip>
  );
}
