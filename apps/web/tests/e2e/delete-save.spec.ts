import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// Mock mode (the default web server): the same flows against the in-memory sample store.
test("library: cancel keeps the document, confirm deletes it and says so", async ({ page }) => {
  await page.goto("/documents");
  const rows = page.getByRole("table", { name: "Documents" }).locator("tbody tr");
  await expect(rows.first()).toBeVisible();
  const before = await rows.count();
  expect(before).toBeGreaterThan(1);

  await rows.first().getByRole("button", { name: /^Delete / }).click();
  const dialog = page.getByRole("dialog", { name: "Delete this document?" });
  await expect(dialog).toContainText("This cannot be undone.");
  await page.screenshot({ path: "../../docs/ui-review/library-delete-dialog-1440.png" });
  expect((await new AxeBuilder({ page }).include("[role=dialog]").withTags(["wcag2a", "wcag2aa"]).analyze()).violations).toEqual([]);
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(rows).toHaveCount(before);

  await rows.first().getByRole("button", { name: /^Delete / }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete document" }).click();
  await expect(page.getByText("Document deleted", { exact: true })).toBeVisible();
  await expect(rows).toHaveCount(before - 1);
  await expect(page).toHaveURL(/\/documents$/); // deleting a row must not open the document
});

test("library: clear all history empties the list and shows the empty state", async ({ page }) => {
  await page.goto("/documents");
  await page.getByRole("button", { name: "Clear all history" }).click();
  await expect(page.getByRole("dialog", { name: "Clear all history?" })).toBeVisible();
  await page.getByRole("dialog").getByRole("button", { name: "Clear all history" }).click();
  await expect(page.getByText(/^History cleared: \d+ documents deleted$/)).toBeVisible();
  await expect(page.getByText("No documents yet")).toBeVisible();
  await expect(page.getByRole("button", { name: "Clear all history" })).toHaveCount(0);
});

test("results: export history downloads a labelled sample file; the original is unavailable for samples; delete returns to the library", async ({ page }) => {
  await page.goto("/documents/doc_8f21/results");
  await page.getByRole("button", { name: "Download" }).click();
  await expect(page.getByRole("button", { name: "Original file" })).toBeDisabled();
  const [dl] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "History (JSON)" }).click()]);
  expect(dl.suggestedFilename()).toMatch(/SAMPLE-DATA\.history\.json$/);
  const body = JSON.parse(await (await import("node:fs/promises")).readFile((await dl.path())!, "utf8"));
  expect(body.document.id).toBe("doc_8f21");
  await expect(page.getByText("History exported", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Delete document" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete document" }).click();
  await expect(page).toHaveURL(/\/documents$/);
  await expect(page.getByText("Document deleted", { exact: true })).toBeVisible();
});

test("delete controls work at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/documents");
  await expect(page.getByRole("button", { name: "Clear all history" })).toBeVisible();
  await page.screenshot({ path: "../../docs/ui-review/library-delete-390.png", fullPage: true });
  await page.getByRole("button", { name: /^Delete / }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.screenshot({ path: "../../docs/ui-review/library-delete-dialog-390.png" });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
});
