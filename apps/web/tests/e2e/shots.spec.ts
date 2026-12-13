import { test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const OUT = path.resolve(import.meta.dirname, "../../../../docs/ui-review");
const SCREENS: [string, string][] = [["overview", "/"], ["upload", "/upload"], ["library", "/documents"], ["processing", "/documents/doc_8f21/processing?speed=200"],
  ["results", "/documents/doc_8f21/results?field=total"], ["recovery", "/documents/doc_8f21/recovery"], ["review", "/review"], ["reports", "/reports"]];
const date = new Date().toISOString().slice(0, 10);

for (const [w, h] of [[1440, 900], [390, 844]] as const) {
  for (const [name, p] of SCREENS) {
    test(`shot ${name} ${w}`, async ({ page }) => {
      fs.mkdirSync(OUT, { recursive: true });
      await page.setViewportSize({ width: w, height: h });
      await page.goto(p);
      await page.waitForTimeout(1200);
      await page.screenshot({ path: path.join(OUT, `${name}-${w}-${date}.png`), fullPage: w < 1000 });
    });
  }
}
