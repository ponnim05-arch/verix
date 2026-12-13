import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { DocumentRowCells } from "@/components/domain/DocumentRow";
import { DataTable } from "@/components/layout/DataTable";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, EmptyState, Input, Select, Skeleton } from "@/components/primitives";
import { useDocuments } from "@/lib/hooks";

export function Library() {
  const nav = useNavigate();
  const [status, setStatus] = useState(""), [category, setCategory] = useState(""), [q, setQ] = useState("");
  const { data, isLoading } = useDocuments({ status, category, q });
  return (
    <>
      <PageHeader title="Documents" subtitle="Every document VERIX has processed" />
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
        <DataTable label="Documents" columns={["Document", "Type", "Status", "Fields", "Uploaded"]}>
          {data?.map((d) => (
            <tr key={d.id} className="cursor-pointer hover:bg-sunk" onClick={() => nav(`/documents/${d.id}/results`)}>
              <DocumentRowCells d={d} />
            </tr>
          ))}
        </DataTable>
      )}
    </>
  );
}
