import { test, expect, Page } from "@playwright/test";
import path from "node:path";
import { pathToFileURL } from "node:url";
const url =
  process.env.DEMO_URL ||
  pathToFileURL(path.resolve("dist/Dispatch.html")).href;
async function audit(page: Page) {
  await page.addScriptTag({
    path: path.resolve("node_modules/axe-core/axe.min.js"),
  });
  const violations = await page.evaluate(async () =>
    (await (window as any).axe.run()).violations.map((v: any) => [
      v.id,
      v.nodes.map((n: any) => [n.target, n.failureSummary]).slice(0, 2),
    ]),
  );
  expect.soft(violations).toEqual([]);
  await expect(
    page.getByRole("button", {
      name: /^(send|close ticket|issue refund|reset password)$/i,
    }),
  ).toHaveCount(0);
}
test.beforeEach(async ({ page }) => {
  await page.goto(url);
  await page.locator(".ticket").first().waitFor();
});
test("six stories, keyboard path and six axe scans", async ({ page }) => {
  await audit(page);
  const first = page.locator(".ticket").first();
  await expect(first).toContainText("4201");
  await first.focus();
  await page.keyboard.press("Enter");
  const modal = page.getByRole("dialog");
  await expect(modal).toContainText("Routing trace");
  await audit(page);
  await page.keyboard.press("Escape");
  await page.keyboard.press("/");
  const search = page.getByRole("searchbox");
  await expect(search).toBeFocused();
  for (const [query, text] of [
    ["4202", "HC-B02"],
    ["4243", "PASSWORD × 1"],
    ["4244", "injection"],
    ["4245", "vulnerable"],
  ]) {
    await search.fill(query);
    await first.click();
    await expect(modal).toContainText(text);
    await page.keyboard.press("Escape");
  }
  for (const name of ["Clusters", "Metrics", "Registries", "Import"]) {
    await page.getByRole("navigation").getByText(name).click();
    if (name === "Clusters") {
      await expect(page.getByText("40 reports")).toBeVisible();
      await expect(page.getByText(/Surge ·/).first()).toBeVisible();
    }
    await audit(page);
  }
});
test("filter deep link, trends and phone layout", async ({ page }) => {
  await page.getByText("Filters", { exact: true }).click();
  await page
    .getByRole("combobox", { name: "Urgency" })
    .selectOption("Critical");
  await page.reload();
  await expect(page.locator(".ticket")).toHaveCount(3);
  await page.getByText("Clear all").click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBe(true);
  const counts = await page.locator(".stat b").allInnerTexts();
  await page.getByRole("navigation").getByText("Metrics").click();
  await page.getByText(/Daily queue trends/).click();
  expect(
    (
      await page
        .locator("table")
        .last()
        .locator("tr")
        .last()
        .locator("td")
        .allInnerTexts()
    ).slice(1),
  ).toEqual(counts);
});
test("writer unlock, required reason and import", async ({ page }) => {
  test.skip(!process.env.DEMO_URL || !process.env.WRITER_KEY);
  await page
    .getByRole("button", { name: "KR · Demo guide and access" })
    .click();
  await page.locator("input[type=password]").fill(process.env.WRITER_KEY!);
  await page.getByText("Unlock writer tools").click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("searchbox").fill("4202");
  await expect(page.locator(".ticket").first()).toContainText("4202");
  await page.locator(".ticket").first().click();
  await page.getByText("Review a decision").click();
  await page
    .getByRole("combobox", { name: "Field" })
    .selectOption("draft_status");
  await page
    .getByRole("combobox", { name: "New value" })
    .selectOption("accepted");
  const save = page.getByText("Record correction", { exact: true });
  await expect(save).toBeDisabled();
  await page
    .getByRole("combobox", { name: "Reason code" })
    .selectOption("Draft reviewed");
  await save.click();
  await expect(
    page.getByText("Correction recorded in the audit log."),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("navigation").getByText("Import").click();
  await page.getByText("Preview redactions").click();
  await expect(page.getByText("My email is [EMAIL]")).toBeVisible();
  await page.getByText("Import valid rows").click();
  await expect(page.locator("table").last()).toContainText(
    "Skipped duplicates",
  );
});
