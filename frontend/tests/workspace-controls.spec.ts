import { test, expect, type Page } from "@playwright/test";

const id = "a".repeat(32);
const options = {
  omit_incident_text: true,
  omit_log_messages: false,
  omit_runbook_content: true,
};

async function shell(page: Page) {
  await page.route("**/readyz", (route) =>
    route.fulfill({ json: { status: "ready" } }),
  );
  await page.route("**/api/incidents?*", (route) =>
    route.fulfill({ json: { items: [] } }),
  );
}

test("sharing preview requires review, invalidates options and downloads exact response bytes", async ({
  page,
}) => {
  await shell(page);
  const content = '{\n  "id": "reviewed-copy",\n  "message": "[REDACTED]"\n}';
  let submitted = "";
  await page.route(`**/api/investigations/${id}**`, (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("sharing-preview"))
      return route.fulfill({
        json: {
          content,
          checksum: "c".repeat(64),
          size: content.length,
          options,
          warning: "Review before sharing.",
          archive_available: false,
        },
      });
    if (path.endsWith("sharing-download")) {
      submitted = route.request().postData() || "";
      return route.fulfill({ body: content, contentType: "application/json" });
    }
    if (path.endsWith("events")) return route.fulfill({ json: { items: [] } });
    if (path.endsWith("artifacts"))
      return route.fulfill({ status: 503, json: { detail: "Not configured" } });
    return route.fulfill({
      json: {
        id,
        status: "cancelled",
        attempts: 0,
        created_at: 1,
        updated_at: 2,
        incident: {
          title: "Synthetic case",
          description: "Synthetic description",
          service: "payment",
          environment: "local",
          release: "v1",
          starts_at: 1,
          ends_at: 2,
        },
        report: null,
        evidence: [],
      },
    });
  });
  await page.goto(`/#${id}`);
  await page.getByRole("button", { name: "Preview sharing copy" }).click();
  await expect(
    page.getByRole("button", { name: "Download sharing copy" }),
  ).toBeDisabled();
  await expect(page.locator(".sharing-preview")).toHaveText(content);
  await page
    .getByLabel("I reviewed this copy for sensitive information.")
    .check();
  await expect(
    page.getByRole("button", { name: "Archive sharing copy" }),
  ).toBeDisabled();
  const ready = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download sharing copy" }).click();
  const download = await ready;
  const stream = await download.createReadStream();
  const chunks = [];
  for await (const chunk of stream!) chunks.push(chunk);
  expect(Buffer.concat(chunks).toString()).toBe(content);
  expect(JSON.parse(submitted).expected_checksum).toBe("c".repeat(64));
  await page.getByLabel("Omit log messages").check();
  await expect(page.locator(".sharing-preview")).toHaveCount(0);
});

test("operations is read-only and clears stale values after an API error", async ({
  page,
}) => {
  await shell(page);
  let fail = false;
  const mutations: string[] = [];
  page.on("request", (request) => {
    if (request.method() !== "GET") mutations.push(request.url());
  });
  await page.route("**/api/diagnostics/operations", (route) =>
    fail
      ? route.fulfill({ status: 503, json: { detail: "Unavailable" } })
      : route.fulfill({
          json: {
            sampled_at: 1,
            investigations: {
              queued: 3,
              running: 1,
              complete: 2,
              failed: 0,
              cancelled: 0,
            },
            archives: { pending_upload: 2, available: 1, failed: 0 },
            oldest_queued_seconds: 17,
            expired_running_leases: 0,
            oldest_pending_archive_seconds: 21,
            provider_or_protocol_stops_24h: 1,
            unknown_model_stops_24h: 0,
            mean_completed_duration_seconds_24h: null,
            limits: { max_pending: 100, new_per_minute: 60 },
            heartbeats: [],
            heartbeats_truncated: false,
          },
        }),
  );
  await page.goto("/#operations");
  await expect(
    page.getByRole("heading", { name: "Archive delivery" }),
  ).toBeVisible();
  await expect(page.getByText("17 s", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  fail = true;
  await expect(page.getByRole("alert")).toContainText(
    "Previous measurements have been cleared",
    { timeout: 8000 },
  );
  await expect(page.getByText("17 s", { exact: true })).toHaveCount(0);
  expect(mutations).toEqual([]);
});
