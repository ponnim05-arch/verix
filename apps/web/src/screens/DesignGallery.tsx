import { useState } from "react";
import { Button, Dialog, EmptyState, Input, Segmented, Select, Skeleton, Tooltip, useToasts } from "@/components/primitives";
import { BeforeAfter } from "@/components/domain/BeforeAfter";
import { CandidateList } from "@/components/domain/CandidateList";
import { ConfidenceMeter } from "@/components/domain/ConfidenceMeter";
import { DocumentRowCells } from "@/components/domain/DocumentRow";
import { DropZone } from "@/components/domain/DropZone";
import { FieldRow } from "@/components/domain/FieldRow";
import { HealingTimeline } from "@/components/domain/HealingTimeline";
import { MetricTile } from "@/components/domain/MetricTile";
import { ReportCard } from "@/components/domain/ReportCard";
import { ReviewCard } from "@/components/domain/ReviewCard";
import { SampleBadge } from "@/components/domain/SampleBadge";
import { StageStepper, type StageView } from "@/components/domain/StageStepper";
import { StatusPill, type PillStatus } from "@/components/domain/StatusPill";
import { ValidatorChip } from "@/components/domain/ValidatorChip";
import type { Stage } from "@/lib/types";
import { store } from "@/mocks/data";

const STATUSES: PillStatus[] = ["verified", "recovered", "needs_review", "unresolved", "failed"];

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="mb-10"><h2 className="t-title mb-4">{title}</h2><div className="panel p-6">{children}</div></section>;
}

/** Hidden `/design` route: every component in every state (UI spec 15). */
export function DesignGallery() {
  const [dark, setDark] = useState(false);
  const [seg, setSeg] = useState("all");
  const [open, setOpen] = useState(false);
  const push = useToasts((s) => s.push);
  const res = store.results.get("doc_8f21")!;
  const hist = store.history.get("doc_8f21")!;
  const rev = store.review[0]!;
  const labels = Object.fromEntries(res.fields.map((f) => [f.key, f.label]));
  const stages = Object.fromEntries(["uploaded", "classification", "ocr", "extraction", "error_detection", "recovery", "source_verification"].map((s, i) => [s,
    ({ state: i < 3 ? "done" : i === 3 ? "active" : "pending", detail: i === 1 ? "Invoice" : undefined, elapsed: i < 3 ? `00:0${i}` : undefined } as StageView)])) as Record<Stage, StageView>;
  stages.recovery = { state: "failed", detail: "Attempt failed" };
  stages.source_verification = { state: "skipped" };
  const setTheme = (d: boolean) => { setDark(d); document.documentElement.dataset.theme = d ? "dark" : "light"; };
  return (
    <div className="mx-auto max-w-[1100px] p-8">
      <header className="mb-8 flex items-center justify-between">
        <h1 className="t-display-lg">Component gallery</h1>
        <Segmented label="Theme" value={dark ? "dark" : "light"} onChange={(v) => setTheme(v === "dark")} options={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }]} />
      </header>
      <Section title="StatusPill">
        <div className="flex flex-wrap gap-3">{STATUSES.map((s) => <StatusPill key={s} status={s} />)}</div>
        <div className="mt-4 flex gap-3">{STATUSES.map((s) => <StatusPill key={s} status={s} iconOnly />)}</div>
      </Section>
      <Section title="Buttons and inputs">
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Process document</Button><Button>Download report</Button><Button variant="ghost">Cancel</Button>
          <Button variant="destructive">Reject</Button><Button variant="primary" disabled>Disabled</Button>
          <Input aria-label="Sample input" placeholder="Search documents" />
          <Select aria-label="Document type"><option>Automatic</option><option>Invoice</option><option>Receipt</option></Select>
          <Tooltip content="Tooltips explain without clutter"><Button>Hover me</Button></Tooltip>
          <Button onClick={() => setOpen(true)}>Open dialog</Button>
          <Button onClick={() => push("Report downloaded")}>Show toast</Button>
        </div>
        <div className="mt-4"><Segmented label="Filter" value={seg} onChange={setSeg} options={[{ value: "all", label: "All" }, { value: "needs", label: "Needs review" }, { value: "rec", label: "Recovered" }]} /></div>
        <Dialog open={open} onOpenChange={setOpen} title="Dialog"><p className="m-0 text-text-2">Focus is trapped here and returned on close.</p></Dialog>
      </Section>
      <Section title="MetricTile">
        <div className="grid grid-cols-4 gap-4">
          <MetricTile label="Processed" value={5} context="documents" /><MetricTile label="Verified" value={1} context="1 of 5 documents" />
          <MetricTile label="Needs review" value={3} context="open the queue" /><MetricTile label="Loading" loading />
        </div>
      </Section>
      <Section title="FieldRow (default, recovered, needs review, not found)">
        <ul className="m-0 list-none p-0">
          {res.fields.filter((f) => ["vendor", "total", "tax", "customer_gstin"].includes(f.key)).map((f) => <FieldRow key={f.key} field={f} expanded={f.key !== "vendor"} />)}
        </ul>
      </Section>
      <Section title="ConfidenceMeter, ValidatorChip, SampleBadge">
        <div className="flex flex-wrap items-center gap-4"><ConfidenceMeter value={0.93} /><ConfidenceMeter value={null} />
          <ValidatorChip v={{ name: "arithmetic", status: "pass", detail: "subtotal + tax = total" }} /><ValidatorChip v={{ name: "crossengine", status: "fail", detail: "engines disagree" }} /><ValidatorChip v={{ name: "gstin", status: "na" }} /><SampleBadge /></div>
      </Section>
      <Section title="CandidateList and BeforeAfter">
        <CandidateList candidates={res.fields.find((f) => f.key === "tax")!.candidates} />
        <div className="mt-4"><BeforeAfter attempt={hist.attempts[0]!} /></div>
      </Section>
      <Section title="StageStepper (done, active, pending, failed, skipped)"><StageStepper stages={stages} /></Section>
      <Section title="HealingTimeline"><HealingTimeline history={hist} labels={labels} fieldCount={res.document.counts.fields} startedAt="2026-12-13T08:12:06Z" /></Section>
      <Section title="DocumentRow">
        <table className="w-full"><tbody>{res.document && [res.document].map((d) => <tr key={d.id} className="h-11"><DocumentRowCells d={d} /></tr>)}</tbody></table>
      </Section>
      <Section title="DropZone"><DropZone onFiles={() => undefined} /></Section>
      <Section title="ReviewCard"><ReviewCard item={rev} onDecide={() => undefined} /></Section>
      <Section title="ReportCard"><ReportCard row={{ document: res.document, generated_at: res.document.uploaded_at, unresolved: 2 }} onDownload={() => undefined} state="ready" /></Section>
      <Section title="Skeleton and EmptyState"><div className="space-y-2"><Skeleton className="h-4 w-1/2" /><Skeleton className="h-4 w-1/3" /></div>
        <EmptyState title="No documents yet" body="Upload an invoice or receipt to see what VERIX reads, checks and repairs." action={<Button variant="primary">Upload documents</Button>} /></Section>
    </div>
  );
}
