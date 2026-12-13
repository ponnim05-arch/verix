import { api } from "@/lib/api";
import { resetStore } from "./data";

beforeEach(() => resetStore());

describe("mock API serves contract fixtures", () => {
  it("overview is labelled sample and computed from documents", async () => {
    const o = await api.overview();
    expect(o.is_sample).toBe(true);
    expect(o.totals.processed).toBe(5);
    expect(o.totals.verified + o.totals.recovered + o.totals.needs_review).toBe(o.totals.processed);
  });
  it("result carries bboxes normalised 0..1", async () => {
    const r = await api.result("doc_8f21");
    const total = r.fields.find((f) => f.key === "total")!;
    expect(total.status).toBe("recovered");
    expect(total.source!.bbox!.every((v) => v >= 0 && v <= 1)).toBe(true);
  });
  it("unknown document returns the contract error shape", async () => {
    await expect(api.result("nope")).rejects.toMatchObject({ status: 404, code: "not_found" });
  });
  it("review decisions remove the item from the queue", async () => {
    const before = await api.review();
    await api.decide(before[0]!.id, "accept", "18.40");
    expect((await api.review()).length).toBe(before.length - 1);
  });
  it("upload adds a sample document", async () => {
    const before = (await api.documents()).length;
    const [d] = await api.upload([new File(["x"], "new.pdf", { type: "application/pdf" })]);
    expect(d!.is_sample).toBe(true);
    // jsdom's File loses its name through Node fetch, so assert on the count, not the filename.
    expect((await api.documents()).length).toBe(before + 1);
  });
});
