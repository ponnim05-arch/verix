import { Skeleton } from "../primitives/Skeleton";

interface Props { label: string; value?: number | string; context?: string; loading?: boolean }

export function MetricTile({ label, value, context, loading }: Props) {
  return (
    <div className="panel flex flex-col gap-1 p-6">
      <span className="t-caption">{label}</span>
      {loading ? <Skeleton className="mt-1 h-9 w-16" /> : <span className="t-display-md num">{value ?? "—"}</span>}
      {loading ? <Skeleton className="mt-1 h-4 w-28" /> : <span className="text-[12px] text-text-2">{context}</span>}
    </div>
  );
}
