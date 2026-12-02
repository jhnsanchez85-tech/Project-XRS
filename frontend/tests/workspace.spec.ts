import { test, expect } from "@playwright/test";
test.beforeEach(async ({ page }) => {
  await page.route("**/health", (route) =>
    route.fulfill({ json: { status: "ok", engine_ready: false } }),
  );
  await page.route("**/study/consent", (route) =>
    route.fulfill({
      json: { version: "", text: "", open: false, instrument: null },
    }),
  );
});
test("missing scientific engine is explicit and no recommendations are fabricated", async ({
  page,
}, testInfo) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Make context part of the decision." }),
  ).toBeVisible();
  await expect(page.getByText("Scientific engine not connected")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "＋ Create project" }),
  ).toBeDisabled();
  await expect(page.locator(".recommendations > li")).toHaveCount(0);
  await page.screenshot({
    path: testInfo.outputPath("workspace.png"),
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Research workspace", exact: true })
    .click();
  await expect(
    page.getByText("The study is not open for enrollment."),
  ).toBeVisible();
});
test.describe("English-only interface", () => {
  test.use({ locale: "es-ES" });
  test("keeps every public section and account form in English in a Spanish browser", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(
      page.getByRole("combobox", { name: /Language|Idioma/ }),
    ).toHaveCount(0);
    await page
      .getByRole("button", { name: "Create account", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Create account", exact: true }),
    ).toBeVisible();
    await page
      .getByRole("button", { name: "Recover password", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Recover password", exact: true }),
    ).toBeVisible();
    await page
      .getByRole("button", { name: "Research workspace", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Research workspace", exact: true }),
    ).toBeVisible();
    await page
      .getByRole("button", { name: "About ProjectXRS", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Integration status", exact: true }),
    ).toBeVisible();
    await expect(page.locator("body")).not.toContainText(
      /Español|Idioma|Iniciar sesión|Proyectos|investigación/,
    );
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page).toHaveURL(/\/about$/);
    await expect(
      page.getByRole("heading", { name: "Integration status", exact: true }),
    ).toBeVisible();
  });
});
test("keyboard skip navigation and responsive layout", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
});
