import { Download } from "lucide-react";
import { formatDate, safeFilename } from "@/lib/format";
import type { ReportRow } from "@/lib/types";
import { Button } from "../primitives/Button";
import { documentPillStatus } from "./DocumentRow";
import { StatusPill } from "./StatusPill";

/** Compact report summary used in the detail drawer. */
export function ReportCard({ row, state = "idle", onDownload }: { row: ReportRow; state?: "idle" | "generating" | "ready"; onDownload: (kind: "pdf" | "json") => void }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between"><span className="t-body-strong">{safeFilename(row.document.filename)}</span><StatusPill status={documentPillStatus(row.document)} /></div>
      <div className="t-caption">Generated {formatDate(row.generated_at)} · {row.unresolved} unresolved</div>
      <div className="flex gap-2">
        <Button variant="secondary" compact disabled={state === "generating"} onClick={() => onDownload("pdf")}><Download size={14} strokeWidth={1.5} />PDF</Button>
        <Button variant="secondary" compact onClick={() => onDownload("json")}><Download size={14} strokeWidth={1.5} />JSON</Button>
      </div>
      <div role="status" className="text-[12px] text-text-2">{state === "generating" ? "Preparing report" : state === "ready" ? "Report ready" : ""}</div>
    </div>
  );
}
