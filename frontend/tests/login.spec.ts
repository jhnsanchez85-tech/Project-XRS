import { test, expect } from "@playwright/test";

test("English account access differentiates platform and researcher accounts", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(
    page.getByRole("radio", { name: "Platform user", exact: true }),
  ).toBeChecked();
  await expect(
    page.getByRole("button", { name: "Research administration", exact: true }),
  ).toHaveCount(0);
  await page.getByRole("radio", { name: "Researcher", exact: true }).check();
  await expect(
    page.getByText("Researcher access is assigned by an administrator.", {
      exact: false,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Sign in · Researcher", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Research administration", exact: true }),
  ).toHaveCount(0);
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await expect(
    page.getByText(
      "New accounts are created as Platform users. Researcher privileges require administrator approval.",
    ),
  ).toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(0);
});
