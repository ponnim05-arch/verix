import { FileText } from "lucide-react";
import { Link } from "react-router-dom";
import { formatDate, safeFilename } from "@/lib/format";
import type { DocumentSummary } from "@/lib/types";
import { DocumentTags } from "./DocumentTags";
import { StatusPill, type PillStatus } from "./StatusPill";

export function documentPillStatus(d: DocumentSummary): PillStatus {
  if (d.processing) return "processing";
  if (d.status === "failed") return "failed";
  if (d.counts.needs_review > 0 || d.status === "needs_review") return "needs_review";
  if ((d.counts.unverified ?? 0) > 0) return "unverified";
  if (d.counts.recovered > 0) return "recovered";
  return "verified";
}

/** A table row: cells only, so Library/Overview/Reports share the same density (UI spec 13.1). */
export function DocumentRowCells({ d }: { d: DocumentSummary }) {
  return (
    <>
      <td className="px-4"><span className="flex items-center gap-3"><span className="flex h-8 w-8 items-center justify-center rounded-sm bg-sunk text-ink-500"><FileText size={16} strokeWidth={1.5} aria-hidden="true" /></span><Link to={`/documents/${d.id}/results`} className="t-body-strong hover:underline">{safeFilename(d.filename)}</Link><DocumentTags d={d} /></span></td>
      <td className="px-4 capitalize text-text-2">{d.category}</td>
      <td className="px-4"><StatusPill status={documentPillStatus(d)} /></td>
      <td className="num px-4 text-text-2">{d.counts.fields} fields · {d.counts.needs_review} to review</td>
      <td className="num px-4 text-text-2">{formatDate(d.uploaded_at)}</td>
    </>
  );
}
