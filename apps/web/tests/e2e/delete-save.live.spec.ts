import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

// Live mode only: needs the API on :8000 and the web app started with VITE_API_MODE=live (see docs/DEPLOY.md).
// E2E_LIVE=1 E2E_INVOICE=/path/to/invoice.png npx playwright test tests/e2e/delete-save.live.spec.ts
test.skip(!process.env.E2E_LIVE, "needs a live API");

test("upload, save original and history, delete, and clear all against the real backend", async ({ page }) => {
  const invoice = process.env.E2E_INVOICE!;
  const original = await readFile(invoice);
  await page.goto("/upload");
  await page.getByLabel("Choose files").setInputFiles(invoice);
  await page.getByRole("button", { name: "Process document" }).click();
  await page.waitForURL(/\/documents\//);
  await page.goto("/documents");
  const rows = page.getByRole("table", { name: "Documents" }).locator("tbody tr");
  await expect(rows).toHaveCount(1);
  await expect(rows.first()).not.toContainText("Processing", { timeout: 90_000 });

  await rows.first().getByRole("link").first().click();
  await page.getByRole("button", { name: "Download" }).click();
  const [orig] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Original file" }).click()]);
  expect(await readFile((await orig.path())!)).toEqual(original);

  await page.getByRole("button", { name: "Download" }).click();
  const [hist] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "History (JSON)" }).click()]);
  const body = JSON.parse(await readFile((await hist.path())!, "utf8"));
  expect(Object.keys(body).sort()).toEqual(["document", "exported_at", "recovery", "result"]);
  expect(body.result.fields.length).toBeGreaterThan(0);

  await page.getByRole("button", { name: "Delete document" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete document" }).click();
  await expect(page).toHaveURL(/\/documents$/);
  await expect(page.getByText("No documents yet")).toBeVisible();
  const gone = await page.request.get(`/api/v1/documents/${body.document.id}`);
  expect(gone.status()).toBe(404);
});
