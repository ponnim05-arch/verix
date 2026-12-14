import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const PDF = { name: "invoice_test.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4\n%fake\n") };

async function axe(page: Page) {
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag22aa"]).analyze();
  return r.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
}

test("sample marker is visible in mock mode", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("sample-badge")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  await expect(page.getByTestId("metric-tiles")).toContainText("Needs review");
});

test("upload rejects a wrong file with the copy-table message and still processes a good one", async ({ page }) => {
  await page.goto("/upload");
  await page.getByLabel("Choose files").setInputFiles({ name: "evil.pdf", mimeType: "application/pdf", buffer: Buffer.from("not a pdf") });
  await expect(page.getByRole("alert")).toContainText("This file type is not supported. Upload a PDF, JPG, JPEG or PNG.");
  await page.getByLabel("Choose files").setInputFiles(PDF);
  await page.getByRole("button", { name: "Process document" }).click();
  await expect(page).toHaveURL(/\/documents\/doc_up\d+\/processing/);
});

test("processing plays the scripted stream in stage order and heals the total", async ({ page }) => {
  await page.goto("/documents/doc_8f21/processing?speed=40");
  const banner = page.getByTestId("completion-banner");
  await expect(banner).toContainText("Processing finished.", { timeout: 15_000 });
  const order = await page.locator("[data-stage]").evaluateAll((els) => els.map((e) => `${e.getAttribute("data-stage")}:${e.getAttribute("data-state")}`));
  expect(order).toEqual(["uploaded:done", "classification:done", "ocr:done", "extraction:done", "error_detection:done", "recovery:done", "source_verification:done"]);
  await expect(page.getByTestId("recovery-inline")).toContainText("Enhance image and re-read");
  await expect(page.getByTestId("recovery-inline")).toContainText("25,000.00");
  await page.getByRole("button", { name: "View results" }).click();
  await expect(page).toHaveURL(/results/);
});

test("results: evidence linking, recovered original reading, not found and keyboard nav", async ({ page }) => {
  await page.goto("/documents/doc_8f21/results");
  await expect(page.getByText("₹25,000.00").first()).toBeVisible();
  await expect(page.locator('li[data-field-key="total"]')).toContainText("₹2,500.00"); // original reading stays visible
  await expect(page.locator('li[data-field-key="customer_gstin"]')).toContainText("Not found in document");
  // select -> connector and region highlight, before/after tags
  await page.locator('li[data-field-key="total"] button').first().click();
  await expect(page.locator('[data-region="total"][data-selected]')).toBeVisible();
  await expect(page.getByTestId("evidence-link")).toBeVisible();
  await expect(page.getByTestId("before-after-tags")).toContainText("Before ₹2,500.00");
  // keyboard: arrows move, Escape clears
  await page.locator('li[data-field-key="vendor"] button').first().click();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator("li[data-selected]")).toHaveAttribute("data-field-key", "customer_name");
  await page.keyboard.press("Escape");
  await expect(page.locator("li[data-selected]")).toHaveCount(0);
  // region -> row linking
  await page.locator('[data-region="invoice_number"]').click();
  await expect(page.locator('li[data-field-key="invoice_number"]')).toHaveAttribute("data-selected", "true");
  // deep link
  await page.goto("/documents/doc_8f21/results?field=tax");
  await expect(page.locator('li[data-field-key="tax"]')).toHaveAttribute("data-selected", "true");
  await expect(page.getByTestId("inline-review")).toBeVisible();
});

test("recovery ledger shows failed attempts with equal weight", async ({ page }) => {
  await page.goto("/documents/doc_8f21/recovery");
  await expect(page.getByText("Attempt failed. The original value was kept.")).toBeVisible();
  await expect(page.getByTestId("unresolved-strip")).toContainText("unresolved");
  await page.goto("/documents/doc_a102/recovery");
  await expect(page.getByText("No errors were detected, so no recovery was needed.")).toBeVisible();
});

test("review: decision is attributed, never labelled verified, and can be undone", async ({ page }) => {
  await page.goto("/review");
  await expect(page.getByText("pending")).toBeVisible();
  const first = page.locator("section[data-review-id]").first();
  await first.getByRole("button", { name: "Accept" }).click();
  await expect(page.getByTestId("review-decided")).toContainText("Accepted");
  await expect(page.getByTestId("review-decided")).toContainText("by you");
  await page.getByRole("button", { name: "Undo" }).click();
  await expect(page.getByTestId("review-decided")).toHaveCount(0);
});

test("reports: JSON and PDF downloads both carry Sample data in the filename", async ({ page }) => {
  await page.goto("/reports");
  const [dl] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "JSON" }).first().click()]);
  expect(dl.suggestedFilename()).toContain("SAMPLE-DATA");
  const [pdf] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "PDF" }).first().click()]);
  expect(pdf.suggestedFilename()).toMatch(/SAMPLE-DATA\.pdf$/);
});

for (const [name, path] of [["overview", "/"], ["upload", "/upload"], ["library", "/documents"], ["results", "/documents/doc_8f21/results"], ["recovery", "/documents/doc_8f21/recovery"], ["review", "/review"], ["reports", "/reports"], ["design", "/design"]] as const) {
  test(`axe: no serious violations on ${name}`, async ({ page }) => {
    await page.goto(path);
    await page.waitForTimeout(600);
    const v = await axe(page);
    expect(v.map((x) => `${x.id}: ${x.nodes.map((n) => n.target.join(" ")).slice(0, 3).join(" | ")}`)).toEqual([]);
  });
}

test("no horizontal page scroll at 390, 768, 1024", async ({ page }) => {
  for (const w of [390, 768, 1024]) {
    await page.setViewportSize({ width: w, height: 800 });
    for (const p of ["/", "/documents/doc_8f21/results", "/review", "/reports"]) {
      await page.goto(p);
      await page.waitForTimeout(300);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(over, `${p} at ${w}`).toBeLessThanOrEqual(0);
    }
  }
});
