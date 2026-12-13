import { IS_MOCK } from "./mode";
import type { DocumentResult } from "./types";

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Sample downloads carry "SAMPLE-DATA" in the filename (UI spec 10). */
export function reportName(filename: string, ext: string): string {
  const base = filename.replace(/\.[^.]+$/, "").replace(/[^\w.-]+/g, "_");
  return `${base}${IS_MOCK ? "_SAMPLE-DATA" : ""}.${ext}`;
}

const csvCell = (v: string | null | undefined) => `"${(v ?? "").replace(/"/g, '""')}"`;

export function resultToCsv(r: DocumentResult): string {
  const rows = [["field", "value", "status", "page", "confidence_score"]];
  const push = (key: string, f: DocumentResult["fields"][number]) => rows.push([key, f.value_raw ?? "", f.status, String(f.source?.page_no ?? ""), f.heuristic_confidence == null ? "" : String(f.heuristic_confidence)]);
  r.fields.forEach((f) => push(f.label, f));
  r.line_items.forEach((li) => Object.entries(li.cells).forEach(([k, f]) => push(`Item ${li.row} ${k}`, f)));
  return rows.map((row) => row.map(csvCell).join(",")).join("\n") + "\n";
}
