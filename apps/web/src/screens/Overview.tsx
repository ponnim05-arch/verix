import { Link, useNavigate } from "react-router-dom";
import { DocumentRowCells } from "@/components/domain/DocumentRow";
import { MetricTile } from "@/components/domain/MetricTile";
import { DataTable } from "@/components/layout/DataTable";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, EmptyState, Skeleton } from "@/components/primitives";
import { useOverview, useReview } from "@/lib/hooks";

export function Overview() {
  const nav = useNavigate();
  const { data, isLoading } = useOverview();
  const review = useReview();
  const t = data?.totals;
  const pct = t && t.processed ? Math.round((t.verified / t.processed) * 100) : null;
  return (
    <>
      <PageHeader title="Overview" subtitle="What VERIX has processed, and what needs your attention" />
      {!isLoading && t?.processed === 0 ? (
        <EmptyState title="No documents yet" body="Upload an invoice or receipt to see what VERIX reads, checks and repairs."
          action={<div className="flex items-center gap-4"><Button variant="primary" onClick={() => nav("/upload")}>Upload documents</Button><Link className="font-semibold text-blue-600 underline" to="/documents">Try a sample document</Link></div>} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-6 lg:grid-cols-4" data-testid="metric-tiles">
            <MetricTile label="Processed" value={t?.processed} context="documents in total" loading={isLoading} />
            <MetricTile label="Verified" value={t?.verified} context={pct === null ? undefined : `${pct}% of ${t!.processed} documents`} loading={isLoading} />
            <MetricTile label="Recovered" value={t?.recovered} context={data ? `${data.recovery.attempts} recovery attempts` : undefined} loading={isLoading} />
            <MetricTile label="Needs review" value={t?.needs_review} context="open the queue" loading={isLoading} />
          </div>
          <div className="mt-8 grid grid-cols-[minmax(0,1fr)] gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
            <section aria-labelledby="recent" className="min-w-0">
              <div className="mb-3 flex items-center justify-between"><h2 id="recent" className="t-title">Recent documents</h2><Link to="/documents" className="font-semibold text-blue-600 underline">View all</Link></div>
              {isLoading ? <Skeleton className="h-48 w-full" /> : (
                <DataTable label="Recent documents" columns={["Document", "Type", "Status", "Fields", "Uploaded"]}>
                  {data?.recent.map((d) => <tr key={d.id} className="cursor-pointer hover:bg-sunk" onClick={() => nav(`/documents/${d.id}/results`)}><DocumentRowCells d={d} /></tr>)}
                </DataTable>
              )}
            </section>
            <section aria-labelledby="attn">
              <h2 id="attn" className="t-title mb-3">Needs your attention</h2>
              <div className="panel divide-y divide-line">
                {review.isLoading && <div className="p-4"><Skeleton className="h-12 w-full" /></div>}
                {review.data?.length === 0 && <p className="m-0 p-4 text-text-2">Nothing to review. Every field was verified or recovered.</p>}
                {review.data?.slice(0, 3).map((r) => (
                  <div key={r.id} className="flex items-center justify-between gap-3 p-4">
                    <div className="min-w-0"><div className="t-body-strong truncate">{r.field_label} on {r.filename}</div><div className="text-[13px] text-text-2">{r.reason}</div></div>
                    <Button compact onClick={() => nav("/review")}>Review</Button>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </>
  );
}
