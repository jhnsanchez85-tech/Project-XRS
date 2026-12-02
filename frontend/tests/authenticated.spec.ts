import { test, expect } from "@playwright/test";
test("verified account persists an isolated project and validates imports", async ({
  page,
}) => {
  test.skip(
    !process.env.E2E_EMAIL || !process.env.E2E_PASSWORD,
    "Requires a controlled verified Supabase test account and configured backend",
  );
  await page.goto("/");
  await page.getByLabel("Email address").fill(process.env.E2E_EMAIL!);
  await page
    .getByLabel("Password", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page
    .getByRole("button", { name: "Sign in · Platform", exact: true })
    .click();
  await expect(page.getByText("Account connected")).toBeVisible();
  const name = `E2E controlled project ${Date.now()}`;
  await page.getByRole("button", { name: "＋ Create project" }).click();
  await page.getByLabel("Project name").fill(name);
  await page
    .getByLabel("Description", { exact: true })
    .fill("Controlled test data; not research data.");
  await page.getByRole("button", { name: "Save project", exact: true }).click();
  await expect(
    page.getByRole("button", { name: new RegExp(name) }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("button", { name: new RegExp(name) }),
  ).toBeVisible();
  await page.getByLabel("Import projects", { exact: true }).setInputFiles({
    name: "invalid.json",
    mimeType: "application/json",
    buffer: Buffer.from('[{"name":"","owner_id":"forbidden"}]'),
  });
  await expect(page.getByRole("alert")).toBeVisible();
  const row = page.locator("article").filter({ hasText: name });
  page.once("dialog", (dialog) => dialog.accept());
  await row.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(row).toHaveCount(0);
});
