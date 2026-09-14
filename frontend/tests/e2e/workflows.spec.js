import { test, expect } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import { makeState, mockApi } from "./fixtures.js";

async function navigate(page, label) {
  const menu = page.getByRole("button", { name: "Open navigation", exact: true });
  if (await menu.isVisible()) await menu.click();
  await page.getByRole("navigation").getByRole("link", { name: label, exact: true }).click();
}

async function capture(page, info, name) {
  await mkdir(resolve("work/screenshots"), { recursive: true });
  await page.screenshot({ path: resolve(`work/screenshots/${info.project.name}-${name}.png`), fullPage: true, animations: "disabled" });
}

async function checkLayout(page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)).toBe(true);
  const unnamed = await page.locator("button:visible").evaluateAll((buttons) => buttons.filter((button) =>
    !button.textContent.trim() && !button.getAttribute("aria-label") && !button.getAttribute("aria-labelledby")).length);
  expect(unnamed).toBe(0);
}

test("all workspace views render cleanly at desktop and mobile sizes", async ({ page }, info) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await mockApi(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Benchmark overview" })).toBeVisible();
  await expect(page.locator(".stat-value").first()).toContainText("169");
  await checkLayout(page);
  await capture(page, info, "overview");
  for (const [label, title, name] of [
    ["Task library", "Task library", "tasks"], ["Sources", "Sources", "sources"],
    ["Benchmark runs", "Benchmark runs", "runs"], ["Review queue", "Review queue", "reviews"],
    ["Daily generation", "Daily generation", "daily"], ["Settings", "Settings", "settings"],
  ]) {
    await navigate(page, label);
    await expect(page.getByRole("heading", { level: 1, name: title, exact: true })).toBeVisible();
    await expect(page.getByText(/Loading (tasks|sources|benchmark runs|review queue|generation jobs|settings)$/)).toHaveCount(0);
    await checkLayout(page);
    await capture(page, info, name);
  }
  expect(errors).toEqual([]);
});

test("full run quotas use calibrated counts, then allow a selected smoke run", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto("/");
  await page.getByRole("button", { name: "New run", exact: true }).click();
  await expect(page.getByRole("button", { name: "Start benchmark" })).toBeDisabled();
  await expect(page.getByText(/Insufficient calibrated tasks/)).toBeVisible();
  await page.getByRole("button", { name: "Close dialog" }).click();
  await navigate(page, "Task library");
  await page.getByRole("checkbox", { name: "Select Natural-number addition identity", exact: true }).check();
  await page.getByRole("button", { name: "Run selected (1)" }).click();
  await expect(page.getByRole("radio", { name: /Full benchmark/ })).toBeDisabled();
  await page.getByLabel("Maximum attempts", { exact: true }).fill("10");
  await page.getByLabel("Tokens per attempt", { exact: true }).fill("8192");
  await page.getByRole("button", { name: "Start smoke test" }).click();
  await expect(page.getByRole("heading", { name: "Run detail", exact: true })).toBeVisible();
  expect(state.requests.find((request) => request.path === "/api/runs" && request.method === "POST").body).toEqual({
    mode: "smoke", seed: 42, max_attempts: 10, max_tokens: 8192, task_ids: ["low-001"],
  });
});

test("full runs submit only when all full_ready quotas are covered", async ({ page }) => {
  const state = makeState();
  state.tiers.forEach((tier) => { tier.full_ready = tier.quota; });
  await mockApi(page, state);
  await page.goto("/");
  await page.getByRole("button", { name: "New run", exact: true }).click();
  await expect(page.getByText("246 tasks / 1,230 points")).toBeVisible();
  await page.getByRole("button", { name: "Start benchmark" }).click();
  await expect(page.getByRole("heading", { name: "Run detail", exact: true })).toBeVisible();
  const body = state.requests.find((request) => request.path === "/api/runs" && request.method === "POST").body;
  expect(body.mode).toBe("full");
  expect(body.task_ids).toBeUndefined();
});

test("bulk seed validation remains pending across navigation and reports failed references", async ({ page }) => {
  const state = makeState();
  state.validationDelay = 2500;
  await mockApi(page, state);
  await page.goto("/#/tasks");
  await page.getByRole("button", { name: "Validate seeds", exact: true }).click({ clickCount: 2 });
  await expect(page.getByRole("button", { name: "Validating seeds", exact: true })).toBeDisabled();
  await navigate(page, "Settings");
  await navigate(page, "Task library");
  await expect(page.getByText("1 of 2 references passed validation.")).toBeVisible();
  await expect(page.getByText("Failed references:")).toBeVisible();
  expect(state.requests.filter((request) => request.path === "/api/corpus/validate").length).toBe(1);
});

test("bulk validation handles infrastructure errors and unlocks retry", async ({ page }) => {
  const state = makeState();
  state.validationFailure = true;
  await mockApi(page, state);
  await page.goto("/#/tasks");
  await page.getByRole("button", { name: "Validate seeds", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("Lean sandbox unavailable");
  await expect(page.getByRole("button", { name: "Validate seeds", exact: true })).toBeEnabled();
  state.validationFailure = false;
  await page.getByRole("button", { name: "Validate seeds", exact: true }).click();
  await expect(page.getByText("1 of 2 references passed validation.")).toBeVisible();
});

test("task filters, curation calibration, and failed reference diagnostics match the API", async ({ page }, info) => {
  const state = await mockApi(page);
  await page.goto("/#/tasks?tier=low");
  await expect(page.getByLabel("Difficulty", { exact: true })).toHaveValue("low");
  await page.getByRole("link", { name: "A bound for a quadratic sequence", exact: true }).click();
  await page.getByRole("button", { name: "Curate task", exact: true }).click();
  await expect(page.getByRole("checkbox", { name: "Difficulty calibrated" })).not.toBeChecked();
  await page.getByLabel("Reviewer name", { exact: true }).fill("Ada");
  await page.getByLabel("Curation notes", { exact: false }).fill("Difficulty and source fidelity have been independently checked.");
  await page.getByRole("checkbox", { name: "Difficulty calibrated" }).check();
  await checkLayout(page);
  await capture(page, info, "curation");
  await page.getByRole("button", { name: "Approve curation" }).click();
  await expect(page.getByText("Curation saved. Readiness reflects the server validation.")).toBeVisible();
  expect(state.requests.find((request) => request.path.endsWith("/curate")).body.difficulty_confirmed).toBe(true);
  state.validationFailure = true;
  await page.getByRole("button", { name: "Validate reference" }).click();
  await expect(page.getByRole("alert")).toContainText("Reference failed kernel validation");
  await expect(page.getByText("Unsolved goals", { exact: true })).toBeVisible();
});

test("task import rejects malformed JSON and imports a candidate", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto("/#/tasks");
  await page.getByRole("button", { name: "Import task", exact: true }).click();
  await page.getByLabel("Task JSON").fill("{bad json}");
  await page.getByRole("button", { name: "Import candidate" }).click();
  await expect(page.getByRole("alert")).toContainText("valid JSON task object");
  await page.getByLabel("Task JSON").fill(JSON.stringify({
    id: "new-task", tier: "low", title: "Imported proof target", statement: "Prove an addition identity.",
  }));
  await page.getByRole("button", { name: "Import candidate" }).click();
  await expect(page.getByRole("heading", { name: "Imported proof target" })).toBeVisible();
  expect(state.tasks.at(-1).status).toBe("candidate");
});

test("sources use the text detail endpoint, restrict extraction tiers, and upload multipart licensing", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto("/#/sources/source-1");
  await expect(page.getByText(/SOURCE DETAIL TEXT/)).toBeVisible();
  await page.getByRole("button", { name: "Extract tasks", exact: true }).click();
  const options = await page.getByRole("dialog").getByLabel("Difficulty", { exact: true }).locator("option").allTextContents();
  expect(options).toEqual(["Low", "Medium", "High", "Xhigh"]);
  await page.getByRole("dialog").getByLabel("Difficulty", { exact: true }).selectOption("xhigh");
  await page.getByLabel("Task count").fill("4");
  await page.getByRole("button", { name: "Queue extraction" }).click();
  await expect(page.getByText("Task extraction queued.")).toBeVisible();
  expect(state.requests.find((request) => request.path.endsWith("/extract")).body).toEqual({ tier: "xhigh", count: 4 });
  await page.getByRole("button", { name: "Upload source", exact: true }).click();
  await page.getByLabel("Source file").setInputFiles({ name: "proof.txt", mimeType: "text/plain", buffer: Buffer.from("Mathematical reference") });
  await page.getByLabel("Source title", { exact: false }).fill("Proof reference");
  await page.getByLabel("License", { exact: true }).fill("CC0-1.0");
  await page.getByRole("dialog").getByRole("button", { name: "Upload source", exact: true }).click();
  await expect(page.getByText("proof.txt uploaded.")).toBeVisible();
  const upload = state.requests.find((request) => request.path === "/api/sources" && request.method === "POST");
  expect(upload.headers["content-type"]).toContain("multipart/form-data");
  expect(upload.raw).toContain("CC0-1.0");
});

test("solver/reviewer settings preserve daily limits and clearly handle endpoint key changes", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto("/#/settings");
  await page.getByLabel("Solver model ID", { exact: true }).fill("new-solver");
  await page.getByLabel("Solver API key", { exact: true }).fill("private-test-key");
  await page.getByRole("button", { name: "Show solver API key", exact: true }).click();
  await expect(page.getByLabel("Solver API key", { exact: true })).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Hide solver API key", exact: true }).click();
  await page.getByRole("button", { name: "Save settings", exact: true }).click();
  await expect(page.getByText("Settings saved.", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Solver API key", { exact: true })).toHaveValue("");
  const saved = state.requests.find((request) => request.method === "PUT").body;
  expect(saved.daily_per_tier).toBe(17);
  expect(saved.arxiv_daily_limit).toBe(31);
  expect(saved.reviewer.api_key).toBeUndefined();
  expect(saved.solver.api_key).toBe("private-test-key");
  await page.getByRole("button", { name: "Test saved solver connection" }).click();
  await expect(page.getByText("Saved connection verified.", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Test saved reviewer connection" }).click();
  await expect(page.getByText("Saved connection verified.", { exact: true })).toHaveCount(2);
  await page.getByLabel("Solver base URL", { exact: true }).fill("http://127.0.0.1:9000/v1");
  await expect(page.getByText("New endpoint: the previous key will be cleared unless replaced.")).toBeVisible();
  await page.getByRole("button", { name: "Save settings", exact: true }).click();
  await expect(page.getByText("Settings saved.", { exact: true })).toBeVisible();
  expect(state.settings.solver.has_key).toBe(false);
  await expect(page.getByLabel("Solver API key", { exact: true })).toHaveAttribute("placeholder", "API key");
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
});

test("reviews use immutable evidence and enforce human-decision prerequisites", async ({ page }, info) => {
  const state = await mockApi(page);
  await page.goto("/#/reviews");
  await page.getByRole("button", { name: "Review proof", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("IMMUTABLE SNAPSHOT: the original mathematical claim.")).toBeVisible();
  await expect(dialog.getByText(/faithfully represents the source/)).toBeVisible();
  await dialog.getByLabel("Reviewer name", { exact: true }).fill("Ada Reviewer");
  await dialog.getByLabel("Review reason", { exact: false }).fill("short");
  await expect(dialog.getByRole("button", { name: "Approve proof" })).toBeDisabled();
  await dialog.getByLabel("Review reason", { exact: false }).fill("The immutable statement and proof faithfully match the original source.");
  await capture(page, info, "review-evidence");
  await dialog.getByRole("button", { name: "Approve proof" }).click();
  await expect(page.getByText("Human approval recorded.")).toBeVisible();
  expect(state.requests.find((request) => request.path === "/api/reviews/item-max" && request.method === "POST").body.verdict).toBe("approve");
  await page.getByRole("button", { name: "Inspect proof", exact: true }).click();
  await expect(dialog.getByRole("button", { name: "Approve proof" })).toBeDisabled();
  await expect(dialog.getByRole("radio", { name: "Reject", exact: true })).toBeDisabled();
});

test("agent retries are bodyless, outstanding-only, and report repeat infrastructure failure", async ({ page }) => {
  const state = makeState();
  state.agentDelay = 800;
  state.agentError = true;
  await mockApi(page, state);
  await page.goto("/#/reviews");
  await expect(page.getByRole("button", { name: "Retry agent", exact: true })).toHaveCount(1);
  await page.getByRole("button", { name: "Retry agent", exact: true }).click();
  await expect(page.getByRole("button", { name: "Retry agent", exact: true })).toBeDisabled();
  await expect(page.getByRole("alert")).toContainText("ProviderError");
  state.agentError = false;
  await page.getByRole("button", { name: "Retry agent", exact: true }).click();
  await expect(page.getByText("Agent review completed.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Retry agent", exact: true })).toHaveCount(0);
  const retries = state.requests.filter((request) => request.path === "/api/reviews/item-agent/agent");
  expect(retries).toHaveLength(2);
  expect(retries.every((request) => request.method === "POST" && request.raw === null)).toBe(true);
});

test("run evidence, authenticated export and cancellation are usable", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto(`/#/runs/${state.runs[0].id}`);
  await page.getByRole("button", { name: "Expand Natural-number addition identity", exact: true }).click();
  await expect(page.getByRole("button", { name: "Copy Immutable target" })).toBeVisible();
  await page.getByRole("button", { name: "Kernel output", exact: true }).click();
  await expect(page.getByText("Lean kernel: no errors", { exact: true })).toBeVisible();
  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export JSON" }).click();
  expect((await downloading).suggestedFilename()).toBe(`leanbenchmark-${state.runs[0].id}.json`);
  await navigate(page, "Benchmark runs");
  await page.getByRole("link", { name: state.runs[1].id, exact: true }).click();
  await page.getByRole("button", { name: "Cancel run", exact: true }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Cancel run", exact: true }).click();
  await expect(page.getByText("Cancelled", { exact: true }).first()).toBeVisible();
});

test("daily jobs show actual added tasks and errors, and queue manual generation", async ({ page }) => {
  const state = await mockApi(page);
  await page.goto("/#/daily");
  await page.getByRole("button", { name: "Expand job daily-20260914" }).click();
  await expect(page.getByRole("alert")).toContainText("arxiv: Rate limit reached");
  await expect(page.getByRole("link", { name: "low-001", exact: true })).toBeVisible();
  await expect(page.locator("dl").getByText("2", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Generate now", exact: true }).click();
  await expect(page.getByText("Daily generation queued.")).toBeVisible();
  expect(state.requests.some((request) => request.path === "/api/daily/run" && request.method === "POST")).toBe(true);
});

test("admin credentials refresh failed resources and dialogs support keyboard focus", async ({ page }) => {
  const state = makeState();
  state.failOverview = true;
  await mockApi(page, state);
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("Mock server unavailable");
  const trigger = page.getByRole("button", { name: "Administrator access", exact: true });
  await trigger.click();
  await expect(page.getByLabel("Administrator token", { exact: false })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await trigger.click();
  await page.getByLabel("Administrator token", { exact: false }).fill("tab-token");
  state.failOverview = false;
  await page.getByRole("button", { name: "Apply token" }).click();
  await expect(page.getByText("Full-benchmark ready", { exact: true })).toBeVisible();
  expect(state.requests.filter((request) => request.path === "/api/overview").at(-1).headers["x-admin-token"]).toBe("tab-token");
  await trigger.click();
  await page.getByRole("button", { name: "Clear token", exact: true }).click();
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
});
