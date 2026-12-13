import type { DocumentResult, ExtractedField } from "./types";

/** A small text-only PDF writer (PDF 1.4, built-in Helvetica), so the Sample-data build can offer a PDF report without a backend and without a new dependency. */
type Style = "title" | "heading" | "body" | "note";
export interface Line { text: string; style: Style }

const PAGE = { w: 595, h: 842, margin: 50 };
const SIZE: Record<Style, number> = { title: 20, heading: 13, body: 10, note: 9 };
const LEADING: Record<Style, number> = { title: 28, heading: 22, body: 14, note: 13 };
const WRAP = 92;

/** Built-in fonts only cover Latin-1: anything else becomes "?" rather than corrupting the file. */
function latin1(s: string): string {
  return Array.from(s.normalize("NFC")).map((ch) => (ch.charCodeAt(0) < 256 && ch.charCodeAt(0) >= 32 ? ch : ch === "\t" ? " " : "?")).join("");
}
const escapePdf = (s: string) => s.replace(/[\\()]/g, (m) => `\\${m}`);

export function wrap(text: string, width = WRAP): string[] {
  const out: string[] = [];
  let cur = "";
  for (const word of text.split(/\s+/).filter(Boolean)) {
    let w = word;
    while (w.length > width) { if (cur) { out.push(cur); cur = ""; } out.push(w.slice(0, width)); w = w.slice(width); }
    if ((cur ? cur.length + 1 : 0) + w.length > width) { out.push(cur); cur = w; } else cur = cur ? `${cur} ${w}` : w;
  }
  if (cur) out.push(cur);
  return out.length ? out : [""];
}

export function buildPdf(lines: Line[], info: { title: string }): Uint8Array {
  const pages: string[][] = [[]];
  let y = PAGE.h - PAGE.margin;
  for (const l of lines) {
    for (const piece of wrap(latin1(l.text))) {
      if (y - LEADING[l.style] < PAGE.margin) { pages.push([]); y = PAGE.h - PAGE.margin; }
      y -= LEADING[l.style];
      const font = l.style === "title" || l.style === "heading" ? "F2" : "F1";
      pages[pages.length - 1]!.push(`BT /${font} ${SIZE[l.style]} Tf ${PAGE.margin} ${y} Td (${escapePdf(piece)}) Tj ET`);
    }
  }
  // Objects: 1 catalog, 2 pages, 3 F1, 4 F2, 5 info, then a page and a content stream per page.
  const objs: string[] = [];
  const kids = pages.map((_, i) => `${6 + 2 * i} 0 R`).join(" ");
  objs[1] = "<< /Type /Catalog /Pages 2 0 R >>";
  objs[2] = `<< /Type /Pages /Kids [${kids}] /Count ${pages.length} >>`;
  objs[3] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>";
  objs[4] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>";
  objs[5] = `<< /Title (${escapePdf(latin1(info.title))}) /Producer (VERIX) >>`;
  pages.forEach((content, i) => {
    const stream = content.join("\n");
    objs[6 + 2 * i] = `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PAGE.w} ${PAGE.h}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${7 + 2 * i} 0 R >>`;
    objs[7 + 2 * i] = `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`;
  });
  let out = "%PDF-1.4\n";
  const offsets: number[] = [];
  for (let n = 1; n < objs.length; n++) { offsets[n] = out.length; out += `${n} 0 obj\n${objs[n]}\nendobj\n`; }
  const xref = out.length;
  out += `xref\n0 ${objs.length}\n0000000000 65535 f \n` + offsets.slice(1).map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("");
  out += `trailer\n<< /Size ${objs.length} /Root 1 0 R /Info 5 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Uint8Array.from(out, (c) => c.charCodeAt(0));
}

const STATUS_WORD: Record<string, string> = { verified: "Verified", recovered: "Recovered", needs_review: "Needs review", unresolved: "Not found" };
const fieldLine = (label: string, f: ExtractedField) =>
  `${label}: ${f.value_raw ?? "not found"}  [${STATUS_WORD[f.status] ?? f.status}${f.source?.page_no ? `, page ${f.source.page_no}` : ""}]`;

/** The report for one document, from the same result the screen shows. Nothing is invented: a missing value is printed as "not found". */
export function resultToPdf(r: DocumentResult, opts: { sample: boolean }): Blob {
  const c = r.document.counts;
  const L: Line[] = [{ text: "VERIX extraction report", style: "title" }];
  if (opts.sample) L.push({ text: "Sample data: this report comes from built-in sample documents, not from real processing.", style: "note" });
  L.push({ text: r.document.filename, style: "heading" },
    { text: `${c.verified} verified, ${c.recovered} recovered, ${c.needs_review} need review, ${c.unresolved} not found (${c.fields} fields)`, style: "body" },
    { text: "Fields", style: "heading" });
  r.fields.forEach((f) => L.push({ text: fieldLine(f.label, f), style: "body" }));
  if (r.line_items.length) {
    L.push({ text: "Line items", style: "heading" });
    r.line_items.forEach((li) => Object.entries(li.cells).forEach(([k, f]) => L.push({ text: fieldLine(`Item ${li.row} ${k}`, f), style: "body" })));
  }
  const open = r.fields.filter((f) => f.status === "needs_review" || f.status === "unresolved");
  L.push({ text: "Needs attention", style: "heading" });
  if (open.length) open.forEach((f) => L.push({ text: `${f.label}: ${STATUS_WORD[f.status]}`, style: "body" }));
  else L.push({ text: "Nothing is waiting for review.", style: "body" });
  return new Blob([buildPdf(L, { title: `VERIX report ${r.document.filename}` }) as BlobPart], { type: "application/pdf" });
}
