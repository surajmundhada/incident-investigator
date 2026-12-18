import { test, expect, type Page, type Route } from "@playwright/test";

async function shell(page: Page) {
  await page.route("**/readyz", (route) =>
    route.fulfill({ json: { status: "ready" } }),
  );
  await page.route("**/api/**", (route) =>
    route.fulfill({ json: { items: [] } }),
  );
}
const id = "a".repeat(32);
for (const [name, routeName, endpoint, label] of [
  [
    "Investigations",
    "investigations",
    "/api/incidents",
    "Loading investigations",
  ],
  ["Applications", "applications", "/api/applications", "Loading applications"],
  [
    "Operations",
    "operations",
    "/api/diagnostics/operations",
    "Loading operations",
  ],
  ["Cache status", "cache", "/api/diagnostics/cache", "Loading cache status"],
  ["Investigation", id, `/api/investigations/${id}`, "Loading investigation"],
]) {
  test(`${name} shows a skeleton and an honest unavailable state`, async ({
    page,
  }) => {
    await shell(page);
    let pending: Route | undefined;
    await page.route("**/api/**", (route) => {
      if (new URL(route.request().url()).pathname === endpoint) {
        pending = route;
        return;
      }
      return route.fulfill({ json: { items: [] } });
    });
    await page.goto(`/#${routeName}`);
    await expect(
      page.getByRole("status", { name: label, exact: true }),
    ).toBeVisible();
    await expect.poll(() => !!pending).toBeTruthy();
    await pending!.fulfill({ status: 503, json: { detail: "Unavailable" } });
    await expect(page.getByRole("alert").first()).toBeVisible();
    await expect(
      page.getByText("No application configurations yet.", { exact: true }),
    ).toHaveCount(0);
  });
}

test("empty Applications action stays on the registration page", async ({
  page,
}) => {
  await shell(page);
  await page.goto("/#applications");
  await expect(
    page.getByText("No application configurations yet.", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Register an application", exact: true })
    .click();
  await expect(page).toHaveURL(/#applications$/);
  await expect(
    page.getByLabel("Application ID", { exact: true }),
  ).toBeVisible();
});

test("new-investigation skeleton becomes a configuration empty state", async ({
  page,
}) => {
  await shell(page);
  let pending: Route | undefined;
  await page.route("**/api/applications", (route) => {
    pending = route;
  });
  await page.goto("/");
  await page
    .getByRole("button", { name: "+ New investigation", exact: true })
    .click();
  await expect(
    page.getByRole("status", {
      name: "Loading application configurations",
      exact: true,
    }),
  ).toBeVisible();
  await expect.poll(() => !!pending).toBeTruthy();
  await pending!.fulfill({ json: { items: [] } });
  await expect(
    page.getByText("No application configuration is available.", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Register an application", exact: true }),
  ).toHaveAttribute("href", "#applications");
});
