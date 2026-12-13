import { reduce, type ProcState } from "./processing";
import { store } from "@/mocks/data";

const run = () => {
  let s = { stages: Object.fromEntries(["uploaded", "classification", "ocr", "extraction", "error_detection", "recovery", "source_verification"].map((k) => [k, { state: "pending" }])), boxes: [], recoveries: [], statuses: {} } as unknown as ProcState;
  const order: string[] = [];
  for (const e of store.events.get("doc_8f21")!) {
    s = reduce(s, e);
    if (e.type === "stage_changed" && e.state === "active") order.push(e.stage!);
  }
  return { s, order };
};

describe("processing reducer over the scripted stream", () => {
  it("activates stages in order", () => {
    expect(run().order.filter((x, i, a) => a.indexOf(x) === i)).toEqual(["classification", "ocr", "extraction", "error_detection", "recovery", "source_verification"]);
  });
  it("ends with every stage done and a summary", () => {
    const { s } = run();
    expect(Object.values(s.stages).every((x) => x.state === "done")).toBe(true);
    expect(s.summary).toMatch(/^Processing finished\./);
  });
  it("draws one region per extracted field and records recovery attempts", () => {
    const { s } = run();
    expect(s.boxes.length).toBeGreaterThan(5);
    expect(s.recoveries.map((r) => r.outcome)).toEqual(["succeeded", "failed"]);
  });
});
