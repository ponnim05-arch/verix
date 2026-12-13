import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TooltipProvider } from "../primitives/Tooltip";
import { CandidateList } from "./CandidateList";
import { FieldRow } from "./FieldRow";
import { HealingTimeline } from "./HealingTimeline";
import { StageStepper, type StageView } from "./StageStepper";
import { STATUS_LABEL, StatusPill, type PillStatus } from "./StatusPill";
import { store } from "@/mocks/data";
import type { Stage } from "@/lib/types";

const wrap = (ui: React.ReactElement) => render(<TooltipProvider>{ui}</TooltipProvider>);

describe("StatusPill", () => {
  it.each(Object.keys(STATUS_LABEL) as PillStatus[])("shows icon + word for %s", (s) => {
    wrap(<StatusPill status={s} />);
    const pill = screen.getByRole("img", { name: STATUS_LABEL[s] });
    expect(pill).toHaveTextContent(STATUS_LABEL[s]);
    expect(pill.querySelector("svg")).not.toBeNull();
  });
  it("icon-only keeps the word as accessible name", () => {
    wrap(<StatusPill status="needs_review" iconOnly />);
    expect(screen.getByRole("img", { name: "Needs review" })).toBeInTheDocument();
  });
});

describe("FieldRow", () => {
  const res = store.results.get("doc_8f21")!;
  const f = (k: string) => res.fields.find((x) => x.key === k)!;
  it("formats amounts in rupees with lakh grouping and shows the original reading when recovered", () => {
    wrap(<ul><FieldRow field={f("total")} /></ul>);
    expect(screen.getByText("₹25,000.00")).toBeInTheDocument();
    expect(screen.getByText("₹2,500.00")).toBeInTheDocument(); // never hidden (UI spec 6.4)
  });
  it("shows 'Not found in document' for unresolved fields and draws no value", () => {
    wrap(<ul><FieldRow field={f("customer_gstin")} /></ul>);
    expect(screen.getByText("Not found in document")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Not found" })).toBeInTheDocument();
  });
  it("selects on click", async () => {
    const onSelect = vi.fn();
    wrap(<ul><FieldRow field={f("vendor")} onSelect={onSelect} /></ul>);
    await userEvent.click(screen.getByRole("button", { expanded: false }));
    expect(onSelect).toHaveBeenCalled();
  });
});

describe("CandidateList", () => {
  it("keeps rejected candidates visible with the reason", () => {
    wrap(<CandidateList candidates={[{ value_raw: "2,500.00", origin: "initial_extraction", rejected_reason: "arithmetic fail" }, { value_raw: "25,000.00", origin: "att_01", accepted: true }]} />);
    expect(screen.getByText("Rejected: arithmetic fail")).toBeInTheDocument();
    expect(screen.getByText("Accepted")).toBeInTheDocument();
  });
});

describe("HealingTimeline", () => {
  it("treats failed attempts with equal weight and the exact copy", () => {
    const h = store.history.get("doc_b077")!;
    wrap(<HealingTimeline history={h} labels={{ tax: "Tax" }} fieldCount={10} />);
    expect(screen.getByText("Attempt failed. The original value was kept.")).toBeInTheDocument();
    expect(screen.getByText(/Unresolved · Tax/)).toBeInTheDocument();
  });
});

describe("StageStepper", () => {
  it("renders the seven stage names from the copy table", () => {
    const stages = Object.fromEntries(["uploaded", "classification", "ocr", "extraction", "error_detection", "recovery", "source_verification"].map((s) => [s, { state: "pending" } as StageView])) as Record<Stage, StageView>;
    wrap(<StageStepper stages={stages} />);
    for (const n of ["Document uploaded", "Classification", "Text recognition", "Extraction", "Error detection", "Recovery", "Source verification"]) expect(screen.getByText(n)).toBeInTheDocument();
  });
});
