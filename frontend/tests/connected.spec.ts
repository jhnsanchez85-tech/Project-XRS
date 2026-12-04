import { test, expect, Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const fixtureApi = process.env.XRS_TEST_API_URL || "http://127.0.0.1:8001";
test.describe("Controlled provider transport with real API and PostgreSQL", () => {
  test.skip(
    !process.env.XRS_CONNECTED_TESTS,
    "Requires isolated browser fixture server; never use production accounts",
  );
  async function login(
    page: Page,
    role: "platform_user" | "researcher" | "administrator" = "platform_user",
  ) {
    const session = await (
      await page.request.get(
        fixtureApi + "/__browser_fixture/session?role=" + role,
      )
    ).json();
    await page.route("https://projectxrs-auth.test/**", async (route) => {
      const headers = {
        "access-control-allow-origin": "*",
        "access-control-allow-headers": "*",
        "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS",
      };
      if (route.request().method() === "OPTIONS")
        await route.fulfill({ status: 204, headers });
      else if (route.request().url().includes("/token"))
        await route.fulfill({ headers, json: session });
      else if (route.request().url().includes("/user"))
        await route.fulfill({ headers, json: session.user });
      else await route.fulfill({ status: 200, headers, json: {} });
    });
    await page.goto("/");
    if (role !== "platform_user")
      await page
        .getByRole("radio", { name: "Researcher", exact: true })
        .check();
    await page.getByLabel("Email address").fill(session.user.email);
    await page
      .getByLabel("Password", { exact: true })
      .fill("Controlled-browser-test-password");
    await page
      .getByRole("button", {
        name:
          role === "platform_user"
            ? "Sign in · Platform"
            : "Sign in · Researcher",
        exact: true,
      })
      .click();
    await expect(page.locator(".topbar .account-type")).toContainText(
      role === "platform_user"
        ? "Platform user"
        : role === "researcher"
          ? "Researcher"
          : "Administrator",
    );
    return session;
  }

  test("login waits for the authoritative profile before exposing connected navigation", async ({
    page,
  }) => {
    let releaseProfile!: () => void;
    let profileRequested!: () => void;
    const released = new Promise<void>((resolve) => {
      releaseProfile = resolve;
    });
    const requested = new Promise<void>((resolve) => {
      profileRequested = resolve;
    });
    await page.route(fixtureApi + "/v1/me", async (route) => {
      profileRequested();
      await released;
      await route.continue();
    });
    const attempt = login(page);
    try {
      await requested;
      await expect(page.locator(".topbar .account-type")).toHaveCount(0);
      await expect(
        page.getByRole("button", { name: "Profile and account", exact: true }),
      ).toHaveCount(0);
    } finally {
      releaseProfile();
    }
    await attempt;
    await page
      .getByRole("button", { name: "Profile and account", exact: true })
      .click();
    await expect(
      page.getByLabel("Display name", { exact: true }),
    ).toBeVisible();
  });

  test("fictional inputs produce saved risk visualizations without scientific results", async ({
    page,
  }) => {
    const session = await login(page);
    const response = await page.request.post(fixtureApi + "/v1/projects", {
      headers: { Authorization: "Bearer " + session.access_token },
      data: { name: "Analytics technical fixture " + crypto.randomUUID() },
    });
    expect(response.status()).toBe(201);
    await page.goto("/projects/" + (await response.json()).id);
    await expect(
      page.getByRole("heading", { name: "Project analytics", exact: true }),
    ).toBeVisible();
    await page
      .getByRole("button", {
        name: "Load fictional test scenario",
        exact: true,
      })
      .click();
    await expect(
      page.getByRole("img", { name: /Risk plot: probability/ }),
    ).toBeVisible();
    await expect(
      page.getByRole("table", { name: "Risk inputs; 0–1 scale" }),
    ).toContainText("Supplier delay");
    await expect(
      page.getByRole("table", { name: "Risk inputs; 0–1 scale" }),
    ).toContainText("0.6");
    await expect(
      page.getByRole("heading", {
        name: "Recommendation metrics",
        exact: true,
      }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", {
        name: "Verified ranking scores",
        exact: true,
      }),
    ).toHaveCount(0);
    await page.reload();
    await expect(
      page.getByRole("table", { name: "Risk inputs; 0–1 scale" }),
    ).toContainText("Supplier delay");
  });

  test("project fields, archive, immutable scenario versions and deep links", async ({
    page,
  }) => {
    await login(page);
    const name = "Browser project " + crypto.randomUUID();
    await page
      .getByRole("button", { name: "＋ Create project", exact: true })
      .click();
    await page.getByLabel("Project name", { exact: true }).fill(name);
    await page
      .getByLabel("Project type", { exact: true })
      .fill("Infrastructure");
    await page
      .getByLabel("Objectives", { exact: true })
      .fill("Controlled operational test fixture.");
    await page
      .getByRole("button", { name: "Save project", exact: true })
      .click();
    const row = page.locator("article.project-row").filter({ hasText: name });
    await expect(row).toBeVisible();
    await row.getByRole("button", { name: "Archive", exact: true }).click();
    await expect(
      row.getByRole("button", { name: "Restore", exact: true }),
    ).toBeVisible();
    await row.getByRole("button", { name: "Restore", exact: true }).click();
    await row.locator(".project-open").click();
    await page
      .getByRole("button", { name: "Create scenario", exact: true })
      .click();
    await page
      .getByLabel("Scenario name", { exact: true })
      .fill("Initial browser scenario");
    await page
      .getByRole("button", { name: "Create scenario", exact: true })
      .last()
      .click();
    await expect(
      page.getByRole("button", {
        name: "Evaluate selected version",
        exact: true,
      }),
    ).toBeDisabled();
    await page
      .getByRole("button", {
        name: "Edit scenario as new version",
        exact: true,
      })
      .click();
    await page
      .getByLabel("Scenario name", { exact: true })
      .fill("Revised browser scenario");
    await page
      .getByRole("button", { name: "Save new scenario version", exact: true })
      .click();
    await expect(
      page
        .getByRole("combobox", { name: "Scenario version", exact: true })
        .locator("option"),
    ).toHaveCount(2);
    const url = page.url();
    expect(url).toContain("/projects/");
    await page.reload();
    await expect(
      page.getByRole("heading", { name: "Scenarios", exact: true }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Decisions and history", exact: true }),
    ).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    await page
      .locator("article.project-row")
      .filter({ hasText: name })
      .getByRole("button", { name: "Delete", exact: true })
      .click();
    await expect(
      page.locator("article.project-row").filter({ hasText: name }),
    ).toHaveCount(0);
  });

  test("import requires preview and confirmation and deduplicates repeated files", async ({
    page,
  }) => {
    await login(page);
    for (const format of ["xlsx", "csv", "json"]) {
      const chooserPromise = page.waitForEvent("filechooser");
      await page
        .getByRole("button", {
          name: "Import " + format.toUpperCase(),
          exact: true,
        })
        .click();
      const chooser = await chooserPromise;
      expect(chooser.isMultiple()).toBe(false);
      await expect(
        page.getByLabel("Import projects", { exact: true }),
      ).toHaveAttribute("accept", "." + format);
      await chooser.setFiles([]);
    }
    const name = "Import browser " + crypto.randomUUID();
    const buffer = Buffer.from(JSON.stringify([{ name }, { name }]));
    await page.getByLabel("Import projects", { exact: true }).setInputFiles({
      name: "projects.json",
      mimeType: "application/json",
      buffer,
    });
    await expect(
      page.getByRole("heading", { name: "Import preview · 2 rows" }),
    ).toBeVisible();
    await expect(
      page.locator("article.project-row").filter({ hasText: name }),
    ).toHaveCount(0);
    await page
      .getByRole("button", { name: "Confirm import", exact: true })
      .click();
    await expect(
      page.getByText("1 projects imported; 1 duplicate rows skipped."),
    ).toBeVisible();
    await expect(
      page.locator("article.project-row").filter({ hasText: name }),
    ).toHaveCount(1);
    await page.getByLabel("Import projects", { exact: true }).setInputFiles({
      name: "projects.json",
      mimeType: "application/json",
      buffer,
    });
    await expect(
      page.getByText(
        "This file has already been confirmed. No duplicate projects were added.",
      ),
    ).toBeVisible();
  });

  for (const format of ["csv", "xlsx", "json"]) {
    test(`guided ${format} import persists and reports invalid rows`, async ({
      page,
    }) => {
      const session = await login(page);
      await page
        .getByRole("button", { name: "Import Projects", exact: true })
        .click();
      await expect(
        page.getByRole("region", { name: "Project import workflow" }),
      ).toBeFocused();
      const template = await page.request.get(
        `${fixtureApi}/v1/imports/template?format=${format}`,
        {
          headers: { Authorization: "Bearer " + session.access_token },
        },
      );
      expect(template.status()).toBe(200);
      const chooserPromise = page.waitForEvent("filechooser");
      await page
        .getByRole("button", {
          name: "Import " + format.toUpperCase(),
          exact: true,
        })
        .click();
      await (
        await chooserPromise
      ).setFiles({
        name: "template." + format,
        mimeType: "application/octet-stream",
        buffer: await template.body(),
      });
      await expect(
        page.getByRole("heading", { name: "Import preview · 1 rows" }),
      ).toBeVisible();
      await page
        .getByRole("button", { name: "Confirm import", exact: true })
        .click();
      await expect(
        page.getByText("1 projects imported; 0 duplicate rows skipped."),
      ).toBeVisible();
      await page.reload();
      await expect(
        page
          .locator("article.project-row")
          .filter({ hasText: "Fictional software delivery project" }),
      ).toHaveCount(1);
      const chooserAgain = page.waitForEvent("filechooser");
      await page
        .getByRole("button", {
          name: "Import " + format.toUpperCase(),
          exact: true,
        })
        .click();
      await (
        await chooserAgain
      ).setFiles({
        name: "template." + format,
        mimeType: "application/octet-stream",
        buffer: await template.body(),
      });
      await expect(
        page.getByText(
          "This file has already been confirmed. No duplicate projects were added.",
        ),
      ).toBeVisible();
      const invalidChooser = page.waitForEvent("filechooser");
      await page
        .getByRole("button", { name: "Import JSON", exact: true })
        .click();
      await (
        await invalidChooser
      ).setFiles({
        name: "invalid.json",
        mimeType: "application/json",
        buffer: Buffer.from('[{"name":"","start_date":"12/01/2026"}]'),
      });
      await expect(
        page
          .getByRole("region", { name: "Project import workflow" })
          .getByRole("alert"),
      ).toContainText("Row 1, column name");
      await expect(
        page
          .getByRole("region", { name: "Project import workflow" })
          .getByRole("alert"),
      ).toContainText("column start_date");
      expect(
        (
          await (
            await page.request.get(fixtureApi + "/v1/projects", {
              headers: { Authorization: "Bearer " + session.access_token },
            })
          ).json()
        ).length,
      ).toBe(1);
    });
  }

  test("profile preferences persist and ordinary accounts cannot open administrative routes", async ({
    page,
  }) => {
    await login(page);
    await expect(
      page.getByRole("button", {
        name: "Platform administration",
        exact: true,
      }),
    ).toHaveCount(0);
    await page
      .getByRole("button", { name: "Profile and account", exact: true })
      .click();
    await page
      .getByLabel("Display name", { exact: true })
      .fill("Controlled profile fixture");
    await page.getByLabel("Use compact spacing", { exact: true }).check();
    await page
      .getByRole("button", { name: "Save profile", exact: true })
      .click();
    await expect(
      page.getByText(
        "Profile saved. Preferences are applied to this workspace and future sessions.",
      ),
    ).toBeVisible();
    await page.reload();
    await expect(
      page.getByLabel("Use compact spacing", { exact: true }),
    ).toBeChecked();
    await expect(page.locator(".shell")).toHaveClass(/compact/);
  });

  test("researcher account has study tools but not administrator role management", async ({
    page,
  }) => {
    await login(page, "researcher");
    await expect(
      page.getByRole("heading", {
        name: "Research administration",
        exact: true,
      }),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Create study draft", exact: true }),
    ).toBeVisible();
    await expect(
      page.getByRole("button", {
        name: "Platform administration",
        exact: true,
      }),
    ).toHaveCount(0);
  });

  test("administrator role changes are audited and revoke the target session", async ({
    page,
  }) => {
    const target = await (
      await page.request.get(
        fixtureApi + "/__browser_fixture/session?role=platform_user",
      )
    ).json();
    await login(page, "administrator");
    await page
      .getByRole("button", { name: "Platform administration", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Accounts and roles", exact: true }),
    ).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    const role = page.getByLabel(
      `Role for Browser fixture platform_user (${target.user.id})`,
      { exact: true },
    );
    await role.selectOption("researcher");
    await expect(role).toHaveValue("researcher");
    await expect(
      page
        .getByRole("cell", { name: "admin.role_changed", exact: true })
        .first(),
    ).toBeVisible();
    const stale = await page.request.get(fixtureApi + "/v1/me", {
      headers: { Authorization: `Bearer ${target.access_token}` },
    });
    expect(stale.status()).toBe(401);
  });

  test("automated accessibility checks cover authenticated forms and account navigation", async ({
    page,
  }) => {
    await login(page);
    await page
      .getByRole("button", { name: "＋ Create project", exact: true })
      .click();
    const result = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(result.violations).toEqual([]);
    await page
      .getByRole("button", { name: "Profile and account", exact: true })
      .click();
    const profile = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(profile.violations).toEqual([]);
  });
});
