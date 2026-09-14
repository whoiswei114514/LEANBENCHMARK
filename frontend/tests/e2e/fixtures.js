import { FALLBACK_TIERS } from "../../src/lib/format.js";

const stamp = "2026-09-14T08:30:00Z";
const task = (id, tier, title, status, fullEligible = false) => ({
  id, tier, title, status, full_eligible: fullEligible,
  statement: `Prove the following statement: ${title}.`,
  formal_statement: "forall (n : Nat), n + 0 = n",
  reference_proof: "by\n  intro n\n  simp",
  source: { title: "Mathematics reference collection", url: "https://example.org/reference", license: "CC0-1.0" },
  verification: status === "ready" ? { passed: true, output: "Lean kernel: no errors" } : null,
  origin: "seed", imports: ["Mathlib"], tags: ["algebra"], readiness_notes: "",
});

export function makeState() {
  const tasks = [
    task("low-001", "low", "Natural-number addition identity", "ready"),
    task("low-002", "low", "A bound for a quadratic sequence", "candidate"),
    task("medium-001", "medium", "Continuity of a finite sum", "ready", true),
    task("high-001", "high", "Convergence in a complete metric space", "ready", true),
    task("xhigh-001", "xhigh", "A spectral bound for regular graphs", "candidate"),
    task("max-001", "max", "Uniqueness under a curvature constraint", "ready", true),
    task("impossible-001", "impossible", "An explicit research target", "candidate"),
    task("medium-002", "medium", "Rejected calibration example", "rejected"),
  ];
  const item = (id, source, status, agent = null) => ({
    id, task_id: source.id, title: source.title, tier: source.tier, status,
    kernel_passed: true, agent_verdict: agent, human_verdict: null,
    points: status === "passed" ? 1 : 0,
    attempts: [
      { index: 1, passed: false, code: "by\n  rfl", output: "Tactic failed: unsolved goals" },
      { index: 2, passed: true, code: "by\n  intro n\n  simp", output: "Lean kernel: no errors" },
    ],
    task_snapshot: { ...source, statement: "IMMUTABLE SNAPSHOT: the original mathematical claim." },
    agent_review: agent ? { verdict: agent, reason: "The proof faithfully represents the source and has no vacuous assumptions.", artifact_sha256: "a".repeat(64) } : null,
  });
  return {
    tasks,
    tiers: FALLBACK_TIERS.map((tier, index) => ({
      ...tier, directory: tier.directory.replace("/Title/", ""),
      ready: tier.quota + 4, full_ready: [73, 46, 39, 8, 3, 0][index], candidates: [27, 14, 21, 12, 2, 1][index],
    })),
    sources: [{
      id: "source-1", title: "Algebra and analysis reference notes", filename: "reference-notes.pdf",
      license: "CC BY 4.0", uploaded_at: stamp, byte_length: 12800, text_length: 12840, kind: "upload",
      text: "SOURCE DETAIL TEXT: Every compact subset of a metric space is closed and bounded.\n\nChapter 2. Algebraic structures and proof exercises.",
    }],
    settings: {
      solver: { base_url: "https://solver.example/v1", model_id: "proof-solver", has_key: true },
      reviewer: { base_url: "https://reviewer.example/v1", model_id: "proof-reviewer", has_key: true },
      daily_enabled: true, daily_hour_utc: 2, daily_per_tier: 17, arxiv_daily_limit: 31,
    },
    runs: [
      {
        id: "a4c1099c175647f787a81184d63b86e2", mode: "smoke", status: "awaiting_review",
        created_at: stamp, score: 1, max_score: 51, model: "proof-solver", reviewer_model: "proof-reviewer",
        seed: 42, max_attempts: 3, max_tokens: 4096,
        items: [item("item-low", tasks[0], "passed"), item("item-max", tasks[5], "awaiting_human", "approve")],
      },
      {
        id: "7b34f6400a6144f596b43036bc1d169d", mode: "full", status: "running",
        created_at: stamp, score: 102, max_score: 1230, model: "proof-solver", reviewer_model: "proof-reviewer",
        seed: 43, max_attempts: 3, max_tokens: 4096,
        items: [{ ...item("item-running", tasks[0], "running"), attempts: [] }],
      },
      {
        id: "e180682cfcae41798f5408a18c26a755", mode: "smoke", status: "awaiting_review",
        created_at: stamp, score: 0, max_score: 50, model: "proof-solver", reviewer_model: "proof-reviewer",
        seed: 44, max_attempts: 3, max_tokens: 4096,
        items: [item("item-agent", tasks[5], "awaiting_agent")],
      },
    ],
    jobs: [{
      id: "daily-20260914", kind: "daily", status: "completed_with_errors", created_at: stamp, finished_at: stamp,
      count: 1, scheduled: true, source_id: null, tier: null, added: ["low-001", "medium-001"],
      errors: [{ stage: "arxiv", error: "Rate limit reached" }],
    }],
    requests: [], validationDelay: 0, failOverview: false, validationFailure: false, agentDelay: 0, agentError: false,
  };
}

export async function mockApi(page, state = makeState()) {
  const summary = (run) => ({ ...run, items: undefined, item_count: run.items.length });
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    const method = request.method();
    const body = request.headers()["content-type"]?.includes("application/json") ? request.postDataJSON() : null;
    state.requests.push({ path, method, body, headers: request.headers(), raw: request.postData() });
    const send = (data, status = 200) => route.fulfill({ status, json: data });
    if (path === "/api/overview") {
      if (state.failOverview) return send({ detail: "Mock server unavailable" }, 503);
      return send({
        tiers: state.tiers, full_count: 246, max_score: 1230, recent_runs: state.runs.map(summary),
        health: { lean: true, runner: { available: true } }, daily: { enabled: state.settings.daily_enabled, jobs: state.jobs },
      });
    }
    if (path === "/api/settings/test") return send({ ok: true, model: state.settings[body.role].model_id });
    if (path === "/api/settings") {
      if (method === "PUT") {
        for (const role of ["solver", "reviewer"]) {
          const same = state.settings[role].base_url === body[role].base_url;
          const hasKey = Boolean(body[role].api_key) || (same && state.settings[role].has_key);
          state.settings[role] = { base_url: body[role].base_url, model_id: body[role].model_id, has_key: hasKey };
        }
        for (const key of ["daily_enabled", "daily_hour_utc", "daily_per_tier", "arxiv_daily_limit"]) state.settings[key] = body[key];
      }
      return send(state.settings);
    }
    if (path === "/api/tasks/import") {
      if (!body.id || !body.title || !body.statement) return send({ detail: "Task ID, title and statement are required" }, 422);
      const imported = { ...body, status: "candidate", full_eligible: false, verification: null };
      state.tasks.push(imported);
      return send(imported);
    }
    if (path === "/api/tasks") return send(state.tasks.filter((entry) =>
      (!url.searchParams.get("tier") || entry.tier === url.searchParams.get("tier")) &&
      (!url.searchParams.get("status") || entry.status === url.searchParams.get("status")),
    ).map(({ reference_proof, ...entry }) => entry));
    if (path.startsWith("/api/tasks/")) {
      const [, , , id, operation] = path.split("/");
      const found = state.tasks.find((entry) => entry.id === decodeURIComponent(id));
      if (!found) return send({ detail: "Task not found" }, 404);
      if (operation === "curate") Object.assign(found, body, {
        status: body.approve ? "ready" : "rejected", full_eligible: body.approve && body.difficulty_confirmed,
        verification: { passed: true, output: "Kernel check passed." },
      });
      if (operation === "validate") Object.assign(found, {
        status: state.validationFailure ? "candidate" : "ready",
        verification: { passed: !state.validationFailure, output: state.validationFailure ? "Unsolved goals" : "Kernel check passed." },
      });
      return send(found);
    }
    if (path === "/api/corpus/validate") {
      if (state.validationDelay) await new Promise((resolve) => setTimeout(resolve, state.validationDelay));
      if (state.validationFailure) return send({ detail: "Lean sandbox unavailable" }, 503);
      state.tasks[1].status = "ready";
      return send({ checked: 2, passed: 1, results: [{ id: "low-002", passed: true }, { id: "high-001", passed: false }] });
    }
    if (path === "/api/sources") {
      if (method === "POST") {
        state.sources.push({ ...state.sources[0], id: "source-uploaded", title: "Uploaded reference", filename: "proof.txt" });
        return send(state.sources.at(-1));
      }
      return send(state.sources.map(({ text, ...source }) => source));
    }
    if (path.startsWith("/api/sources/")) {
      const [, , , id, operation] = path.split("/");
      if (operation === "extract") {
        const job = { id: "extract-1", kind: "extract", status: "queued", source_id: id, ...body, added: [], errors: [], created_at: stamp };
        state.jobs.unshift(job);
        return send(job);
      }
      return send(state.sources.find((entry) => entry.id === id));
    }
    if (path === "/api/runs") {
      if (method === "POST") {
        const run = { ...state.runs[1], ...body, id: "run-created", status: "queued", items: [] };
        state.runs.unshift(run);
        return send(run);
      }
      return send(state.runs.map(summary));
    }
    if (path.startsWith("/api/runs/")) {
      const [, , , id, operation] = path.split("/");
      const run = state.runs.find((entry) => entry.id === id);
      if (!run) return send({ detail: "Run not found" }, 404);
      if (operation === "cancel") run.status = "cancelled";
      return send(run);
    }
    if (path === "/api/reviews") return send(state.runs.flatMap((run) =>
      run.items.filter((item) => ["awaiting_human", "awaiting_agent"].includes(item.status))
        .map((item) => ({ ...item, run_id: run.id, model: run.model }))));
    if (path.startsWith("/api/reviews/")) {
      if (path.endsWith("/agent")) {
        if (state.agentDelay) await new Promise((resolve) => setTimeout(resolve, state.agentDelay));
        const item = state.runs.flatMap((run) => run.items).find((entry) => entry.id === path.split("/").at(-2));
        if (state.agentError) {
          item.agent_review = { error: "ProviderError" };
          return send(item);
        }
        Object.assign(item, {
          status: "awaiting_human", agent_verdict: "approve",
          agent_review: { reason: "Independent review confirms the target faithfully matches the source." },
        });
        return send(item);
      }
      const id = path.split("/").at(-1);
      const item = state.runs.flatMap((run) => run.items).find((entry) => entry.id === id);
      Object.assign(item, { human_verdict: body.verdict, human_review: body, status: body.verdict === "approve" ? "passed" : "rejected" });
      return send(item);
    }
    if (path === "/api/daily/run") {
      const job = { id: "daily-new", kind: "daily", status: "queued", created_at: stamp, added: [], errors: [] };
      state.jobs.unshift(job);
      return send(job);
    }
    if (path === "/api/daily") return send(state.jobs);
    return send({ detail: `Unmocked route: ${method} ${path}` }, 500);
  });
  return state;
}
