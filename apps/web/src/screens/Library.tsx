import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ConfirmDelete } from "@/components/domain/ConfirmDelete";
import { DocumentRowCells } from "@/components/domain/DocumentRow";
import { DataTable } from "@/components/layout/DataTable";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, EmptyState, Input, Select, Skeleton, useToasts } from "@/components/primitives";
import { safeFilename } from "@/lib/format";
import { useClearAll, useDeleteDocument, useDocuments } from "@/lib/hooks";
import type { DocumentSummary } from "@/lib/types";

export function Library() {
  const nav = useNavigate();
  const [status, setStatus] = useState(""), [category, setCategory] = useState(""), [q, setQ] = useState("");
  const { data, isLoading } = useDocuments({ status, category, q });
  const { push } = useToasts();
  const [target, setTarget] = useState<DocumentSummary | null>(null), [clearOpen, setClearOpen] = useState(false);
  const del = useDeleteDocument(), clear = useClearAll();
  const fail = (e: unknown, fallback: string) => push(e instanceof Error && e.message ? e.message : fallback);
  return (
    <>
      <PageHeader title="Documents" subtitle="Every document VERIX has processed"
        actions={data && data.length > 0 ? <Button variant="destructive" onClick={() => setClearOpen(true)}>Clear all history</Button> : undefined} />
      <div className="mb-4 flex flex-wrap gap-3">
        <Input aria-label="Search documents" placeholder="Search documents" value={q} onChange={(e) => setQ(e.target.value)} />
        <Select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option><option value="verified">Verified</option><option value="partially_verified">Partially verified</option><option value="needs_review">Needs review</option>
        </Select>
        <Select aria-label="Document type" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All types</option><option value="invoice">Invoice</option><option value="receipt">Receipt</option>
        </Select>
      </div>
      {isLoading ? <Skeleton className="h-64 w-full" /> : data && data.length === 0 ? (
        <EmptyState title="No documents yet" body="Nothing matches these filters, or no documents have been uploaded." action={<Button variant="primary" onClick={() => nav("/upload")}>Upload documents</Button>} />
      ) : (
        <DataTable label="Documents" columns={["Document", "Type", "Status", "Fields", "Uploaded", "Actions"]}>
          {data?.map((d) => (
            <tr key={d.id} className="cursor-pointer hover:bg-sunk" onClick={() => nav(`/documents/${d.id}/results`)}>
              <DocumentRowCells d={d} />
              <td className="sticky right-0 bg-surface px-4 text-right">
                <Button variant="ghost" compact disabled={d.processing} title={d.processing ? "Wait for processing to finish" : undefined}
                  aria-label={`Delete ${safeFilename(d.filename)}`} onClick={(e) => { e.stopPropagation(); setTarget(d); }}>Delete</Button>
              </td>
            </tr>
          ))}
        </DataTable>
      )}
      <ConfirmDelete open={target !== null} onOpenChange={(o) => !o && setTarget(null)} busy={del.isPending}
        title="Delete this document?" confirmLabel="Delete document"
        body={<>This permanently removes <strong>{target ? safeFilename(target.filename) : ""}</strong>, its extracted values and its history. This cannot be undone.</>}
        onConfirm={() => target && del.mutate(target.id, { onSuccess: () => { setTarget(null); push("Document deleted"); }, onError: (e) => { setTarget(null); fail(e, "The document could not be deleted. Try again."); } })} />
      <ConfirmDelete open={clearOpen} onOpenChange={setClearOpen} busy={clear.isPending}
        title="Clear all history?" confirmLabel="Clear all history"
        body="This permanently removes every document, its extracted values and its history. This cannot be undone."
        onConfirm={() => clear.mutate(undefined, { onSuccess: (r) => { setClearOpen(false); push(`History cleared: ${r.deleted} ${r.deleted === 1 ? "document" : "documents"} deleted`); }, onError: (e) => { setClearOpen(false); fail(e, "The history could not be cleared. Try again."); } })} />
    </>
  );
}
