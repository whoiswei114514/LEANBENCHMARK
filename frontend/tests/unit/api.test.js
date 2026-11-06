import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { api, ApiError, hasAdminToken, setAdminToken, settingsPayload, taskQuery } from "../../src/lib/api.js";
import { asList, bytes, FALLBACK_TIERS, number, safeUrl, tierGates, verdictPassed } from "../../src/lib/format.js";
import { forwardLocalOrigin } from "../../vite.config.js";

const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; setAdminToken(""); });

test("settings preserve counts and omit blank secrets", () => {
  const payload = settingsPayload({
    solver: { base_url: " http://localhost:9000/v1 ", model_id: " proof-model ", api_key: " " },
    reviewer: { base_url: "https://review.example/v1", model_id: "review-model", api_key: " secret " },
    daily_enabled: true, daily_hour_utc: "7", daily_per_tier: "17", arxiv_daily_limit: "31",
  });
  assert.deepEqual(payload, {
    solver: { base_url: "http://localhost:9000/v1", model_id: "proof-model" },
    reviewer: { base_url: "https://review.example/v1", model_id: "review-model", api_key: "secret" },
    daily_enabled: true, daily_hour_utc: 7, daily_per_tier: 17, arxiv_daily_limit: 31,
  });
});

test("API attaches tab-scoped credentials without caching responses", async () => {
  setAdminToken(" admin-test ");
  assert.equal(hasAdminToken(), true);
  globalThis.fetch = async (path, options) => {
    assert.equal(path, "/api/settings/test");
    assert.equal(options.headers["X-Admin-Token"], "admin-test");
    assert.equal(options.cache, "no-store");
    assert.equal(options.credentials, "same-origin");
    assert.equal(options.body, '{"role":"solver"}');
    return new Response('{"ok":true}');
  };
  assert.deepEqual(await api("/api/settings/test", { method: "POST", body: { role: "solver" } }), { ok: true });
  setAdminToken("");
  assert.equal(hasAdminToken(), false);
});

test("validation errors display fields but never echo sensitive input", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({
    detail: [{ loc: ["body", "solver", "base_url"], msg: "Invalid URL", input: "private-key" }],
  }), { status: 422 });
  await assert.rejects(api("/api/settings"), (error) =>
    error instanceof ApiError && error.status === 422 && error.message === "solver.base_url: Invalid URL");
});

test("multipart uploads let fetch generate its own boundary", async () => {
  const body = new FormData();
  body.append("file", new Blob(["proof"]), "proof.txt");
  globalThis.fetch = async (_path, options) => {
    assert.equal(options.headers["Content-Type"], undefined);
    assert.equal(options.body, body);
    return new Response('{"id":"source-1"}');
  };
  assert.deepEqual(await api("/api/sources", { method: "POST", body }), { id: "source-1" });
});

test("long requests have no client deadline and preserve cancellation", async () => {
  const controller = new AbortController();
  globalThis.fetch = async (_path, options) => {
    assert.equal(options.signal, undefined);
    return new Response('{"checked":1,"passed":1}');
  };
  assert.equal((await api("/api/corpus/validate", { method: "POST" })).passed, 1);
  globalThis.fetch = async (_path, options) => {
    assert.equal(options.signal, controller.signal);
    throw new DOMException("Aborted", "AbortError");
  };
  await assert.rejects(api("/api/tasks", { signal: controller.signal }), { name: "AbortError" });
});

test("network and non-JSON server failures have useful messages", async () => {
  globalThis.fetch = async () => { throw new TypeError("fetch failed"); };
  await assert.rejects(api("/api/tasks"), /Cannot reach/);
  globalThis.fetch = async () => new Response("<html>Bad gateway</html>", { status: 502 });
  await assert.rejects(api("/api/tasks"), /Request failed \(502\)/);
  globalThis.fetch = async () => new Response("not-json");
  await assert.rejects(api("/api/tasks"), /invalid response/);
});

test("tier IDs, weights, and query filters match the protocol", () => {
  assert.equal(FALLBACK_TIERS.at(-1).id, "impossible");
  assert.equal(FALLBACK_TIERS.reduce((sum, tier) => sum + tier.quota, 0), 246);
  assert.equal(FALLBACK_TIERS.reduce((sum, tier) => sum + tier.quota * tier.points, 0), 1230);
  assert.equal(taskQuery("", ""), "/api/tasks");
  assert.equal(taskQuery("impossible", "rejected"), "/api/tasks?tier=impossible&status=rejected");
  assert.deepEqual(tierGates("max"), { agent: true, human: true });
  assert.deepEqual(tierGates("xhigh"), { agent: true, human: false });
  assert.deepEqual(tierGates("low"), { agent: false, human: false });
  assert.equal(verdictPassed("approve"), true);
  assert.equal(verdictPassed("reject"), false);
});

test("external source URLs reject executable and relative schemes", () => {
  assert.equal(safeUrl("javascript:alert(1)"), null);
  assert.equal(safeUrl("data:text/html,test"), null);
  assert.equal(safeUrl("/api/settings"), null);
  assert.equal(safeUrl("https://arxiv.org/abs/1234.5678"), "https://arxiv.org/abs/1234.5678");
  assert.equal(number(1230), "1,230");
  assert.equal(number(undefined), "-");
  assert.equal(bytes(2048), "2.0 KB");
  assert.deepEqual(asList({ tasks: [1] }, "tasks"), [1]);
});

test("Vite only forwards origins matching the incoming development host", () => {
  const headers = {};
  const proxy = { setHeader: (key, value) => { headers[key] = value; } };
  forwardLocalOrigin(proxy, { headers: { origin: "http://127.0.0.1:5173", host: "127.0.0.1:5173" } });
  assert.equal(headers.Origin, "http://127.0.0.1:18765");
  delete headers.Origin;
  forwardLocalOrigin(proxy, { headers: { origin: "https://untrusted.example", host: "127.0.0.1:5173" } });
  assert.equal(headers.Origin, undefined);
  forwardLocalOrigin(proxy, { headers: {} });
  assert.equal(headers.Origin, undefined);
});
