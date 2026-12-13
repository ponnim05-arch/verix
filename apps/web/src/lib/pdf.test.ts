import { buildPdf, resultToPdf, wrap, type Line } from "./pdf";
import type { DocumentResult } from "./types";

const text = (b: Uint8Array) => Array.from(b, (c) => String.fromCharCode(c)).join("");

describe("buildPdf", () => {
  it("writes a well-formed file whose xref offsets point at the objects", () => {
    const s = text(buildPdf([{ text: "Hello", style: "title" }], { title: "t" }));
    expect(s.startsWith("%PDF-1.4")).toBe(true);
    expect(s.trimEnd().endsWith("%%EOF")).toBe(true);
    const xrefAt = Number(/startxref\n(\d+)/.exec(s)![1]);
    expect(s.slice(xrefAt, xrefAt + 4)).toBe("xref");
    const entries = [...s.slice(xrefAt).matchAll(/^(\d{10}) 00000 n $/gm)].map((m) => Number(m[1]));
    entries.forEach((o, i) => expect(s.slice(o).startsWith(`${i + 1} 0 obj`)).toBe(true));
  });
  it("escapes parentheses and backslashes and replaces characters the built-in font cannot show", () => {
    const s = text(buildPdf([{ text: "a (b) \\ c ₹ d", style: "body" }], { title: "t" }));
    expect(s).toContain("(a \\(b\\) \\\\ c ? d)");
  });
  it("starts a new page when the text does not fit", () => {
    const lines: Line[] = Array.from({ length: 120 }, (_, i) => ({ text: `line ${i}`, style: "body" as const }));
    expect(/\/Count (\d+)/.exec(text(buildPdf(lines, { title: "t" })))![1]).toBe("3");
  });
});

describe("wrap", () => {
  it("wraps at the width and splits a word longer than a line", () => {
    expect(wrap("aaa bbb ccc", 7)).toEqual(["aaa bbb", "ccc"]);
    expect(wrap("x".repeat(10), 4)).toEqual(["xxxx", "xxxx", "xx"]);
  });
});

describe("resultToPdf", () => {
  const r = {
    document: { filename: "invoice_1.png", counts: { fields: 2, verified: 1, recovered: 0, needs_review: 0, unresolved: 1 } },
    fields: [{ key: "total", label: "Total amount", value_raw: "1,000.00", status: "verified", source: { page_no: 1 } }, { key: "tax", label: "Tax", value_raw: null, status: "unresolved", source: null }],
    line_items: [],
  } as unknown as DocumentResult;
  it("labels sample data, prints a missing value as not found and never invents one", async () => {
    const t = await resultToPdf(r, { sample: true }).text();
    expect(t).toContain("Sample data");
    expect(t).toContain("Total amount: 1,000.00");
    expect(t).toContain("Tax: not found");
    expect((await resultToPdf(r, { sample: false }).text())).not.toContain("Sample data");
  });
});
