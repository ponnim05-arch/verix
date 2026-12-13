import { useState } from "react";
import { DocumentRowCells } from "@/components/domain/DocumentRow";
import { EvidenceCrop } from "@/components/domain/EvidenceCrop";
import { ReportCard } from "@/components/domain/ReportCard";
import { DataTable } from "@/components/layout/DataTable";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, Dialog, Skeleton, useToasts } from "@/components/primitives";
import { api } from "@/lib/api";
import { reportName, saveBlob } from "@/lib/download";
import { resultToPdf } from "@/lib/pdf";
import { formatDate, safeFilename } from "@/lib/format";
import { useRecovery, useReports, useResult } from "@/lib/hooks";
import { IS_MOCK } from "@/lib/mode";
import type { ReportRow } from "@/lib/types";
import { documentPillStatus } from "@/components/domain/DocumentRow";
import { StatusPill } from "@/components/domain/StatusPill";

export function Reports() {
  const { data, isLoading } = useReports();
  const [open, setOpen] = useState<ReportRow | null>(null);
  return (
    <>
      <PageHeader title="Reports" subtitle="Generated from completed documents." />
      {isLoading ? <Skeleton className="h-48 w-full" /> : (
        <DataTable label="Reports" columns={["Document", "Status", "Generated", "Unresolved", "Download"]}>
          {data?.map((r) => (
            <tr key={r.document.id} className="hover:bg-sunk">
              <td className="px-4"><button type="button" className="t-body-strong text-left hover:underline" onClick={() => setOpen(r)}>{safeFilename(r.document.filename)}</button></td>
              <td className="px-4"><StatusPill status={documentPillStatus(r.document)} /></td>
              <td className="num px-4 text-text-2">{formatDate(r.generated_at)}</td>
              <td className="num px-4 text-text-2">{r.unresolved}</td>
              <td className="px-4"><DownloadButtons row={r} /></td>
            </tr>
          ))}
        </DataTable>
      )}
      <Dialog open={!!open} onOpenChange={(o) => !o && setOpen(null)} title="Report details" side="right">
        {open && <Detail row={open} />}
      </Dialog>
    </>
  );
}

function useDownload(row: ReportRow) {
  const push = useToasts((s) => s.push);
  const [state, setState] = useState<"idle" | "generating" | "ready">("idle");
  return { state, run: async (kind: "json" | "pdf") => {
    setState("generating");
    try {
      if (kind === "pdf" && IS_MOCK) {
        saveBlob(resultToPdf(await api.result(row.document.id), { sample: true }), reportName(row.document.filename, "pdf"));
        setState("ready"); push("Report downloaded"); return;
      }
      const r = await fetch(kind === "json" ? api.reportJsonUrl(row.document.id) : api.reportPdfUrl(row.document.id));
      if (!r.ok) throw new Error("report failed");
      saveBlob(await r.blob(), reportName(row.document.filename, kind));
      setState("ready"); push("Report downloaded");
    } catch { setState("idle"); push("The report could not be created. Try again."); }
  } };
}

function DownloadButtons({ row }: { row: ReportRow }) {
  const { run } = useDownload(row);
  return <div className="flex gap-2"><Button compact onClick={() => void run("pdf")}>PDF</Button><Button compact onClick={() => void run("json")}>JSON</Button></div>;
}

function Detail({ row }: { row: ReportRow }) {
  const { state, run } = useDownload(row);
  const res = useResult(row.document.id), hist = useRecovery(row.document.id);
  const c = row.document.counts;
  const evidence = res.data?.fields.filter((f) => (f.status === "recovered" || f.status === "needs_review") && f.source?.bbox) ?? [];
  const page = res.data?.pages[0];
  return (
    <div className="space-y-6">
      <ReportCard row={row} state={state} onDownload={(k) => void run(k)} />
      <section><h3 className="t-title mb-2 text-[15px]">Summary</h3>
        <p className="m-0 num text-text-2">{c.verified} verified · {c.recovered} recovered · {c.needs_review} needs review · {c.unresolved} not found</p></section>
      <section><h3 className="t-title mb-2 text-[15px]">Source evidence</h3>
        {evidence.length === 0 ? <p className="m-0 text-text-2">No recovered or uncertain fields.</p> : (
          <div className="space-y-3">{evidence.map((f) => page && <figure key={f.key} className="m-0"><EvidenceCrop imageUrl={page.image_url} bbox={f.source!.bbox!} pageWidth={page.width} pageHeight={page.height} width={280} alt={`Source region for ${f.label}`} /><figcaption className="t-caption mt-1">{f.label} · {f.status === "recovered" ? "Recovered" : "Needs review"}</figcaption></figure>)}</div>
        )}</section>
      <section><h3 className="t-title mb-2 text-[15px]">Processing history</h3>
        {hist.data?.attempts.length ? <ul className="m-0 list-none space-y-1 p-0 text-text-2">{hist.data.attempts.map((a) => <li key={a.id}>{a.field_key}: {a.outcome === "succeeded" ? "recovered" : "attempt failed"}</li>)}</ul> : <p className="m-0 text-text-2">No errors were detected, so no recovery was needed.</p>}</section>
      <section><h3 className="t-title mb-2 text-[15px]">Unresolved</h3>
        {hist.data?.unresolved.length ? <ul className="m-0 list-none space-y-1 p-0 text-text-2">{hist.data.unresolved.map((u) => <li key={u.field_key}>{u.field_key}: {u.reason}</li>)}</ul> : <p className="m-0 text-text-2">None.</p>}</section>
    </div>
  );
}

export { DocumentRowCells };
