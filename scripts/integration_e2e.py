"""Compiler-guided repair with a deterministic HTTP fixture, NOT an LLM score."""
from __future__ import annotations

import asyncio
import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from leanbenchmark.domain import RunRequest, Task
from leanbenchmark.engine import Engine
from leanbenchmark.store import Store
from verify_installation import check


class Fixture(BaseHTTPRequestHandler):
    requests = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.requests.append(body)
        repaired = any("Lean diagnostic:" in message["content"] for message in body["messages"])
        content = "by\n  intro n\n  omega" if repaired else "by\n  rfl"
        payload = json.dumps({
            "model": "deterministic-http-fixture-not-an-llm",
            "choices": [{"message": {"content": content}}],
            "usage": {"total_tokens": 0},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class RealDockerChecker:
    async def health(self):
        return {"available": True, "toolchain": "leanprover/lean4:v4.33.1",
                "image": "leanbenchmark-lean:4.33.1"}

    async def check(self, statement, proof):
        return await asyncio.to_thread(check, "leanbenchmark-lean:4.33.1", statement, proof)


async def run(root, endpoint):
    store = Store(root)
    store.save_settings({
        "solver": {"base_url": endpoint, "model_id": "deterministic-fixture", "api_key": ""},
        "reviewer": {"base_url": endpoint, "model_id": "", "api_key": ""},
        "daily_enabled": False, "daily_hour_utc": 2,
    })
    task = Task(
        id="integration-fixture", tier="low", title="Infrastructure fixture, not a benchmark result",
        statement="Every natural n satisfies n <= n+3.",
        formal_statement="forall n : Nat, n <= n + 3", status="ready", full_eligible=False,
        reference_proof="by\n  intro n\n  omega\n  -- PRIVATE_REFERENCE_CANARY",
    ).model_dump()
    task["verification"] = {"passed": True, "fixture_admission": True}
    store.put("tasks", task)
    engine = Engine(store, RealDockerChecker())
    created = engine.create(RunRequest(mode="smoke", max_attempts=2))
    await asyncio.gather(*list(engine.running.values()))
    result = store.get("runs", created["id"])
    item = result["items"][0]
    success = (
        result["status"] == "completed" and item["kernel_passed"]
        and len(item["attempts"]) == 2
        and not item["attempts"][0]["passed"] and item["attempts"][1]["passed"]
    )
    report = {
        "test": "real Docker Lean + HTTP fixture + compiler-guided repair",
        "passed": success, "provider": "deterministic fixture, not an LLM",
        "attempts": item["attempts"],
        "reference_solution_not_sent": all(
            "PRIVATE_REFERENCE_CANARY" not in str(request["messages"]) for request in Fixture.requests
        ),
        "notice": "No model capability score or genuine human approval is claimed.",
    }
    report_path = Path("work/integration-e2e.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))
    return 0 if success else 1


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 0), Fixture)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="leanbenchmark-e2e-") as directory:
            code = asyncio.run(run(Path(directory), f"http://127.0.0.1:{server.server_port}/v1"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    raise SystemExit(code)
