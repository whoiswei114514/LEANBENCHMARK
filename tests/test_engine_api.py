import asyncio
import json
import time

import pytest
from fastapi.testclient import TestClient

from conftest import configure, task_record
from leanbenchmark.app import create_app
from leanbenchmark.domain import TIERS, RunRequest
from leanbenchmark.engine import Engine
from leanbenchmark.providers import ChatProvider


async def completion(self, messages, max_tokens=4096):
    if "reviewer" in self.model_id:
        content = json.dumps({"verdict": "approve", "reason": "Fixture semantic alignment approved",
                              "scope_match": True, "vacuity_detected": False, "reference_shortcut": False})
    else:
        content = "by\n  intro n\n  rfl"
    return {"content": content, "usage": {"total_tokens": 10}, "model": self.model_id}


@pytest.mark.asyncio
async def test_smoke_execution_scoring_and_secret_absence(store, checker, monkeypatch):
    configure(store)
    for tier in TIERS:
        store.put("tasks", task_record(tier))
    monkeypatch.setattr(ChatProvider, "complete", completion)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(mode="smoke"))
    await asyncio.gather(*list(engine.running.values()))
    final = store.get("runs", run["id"])
    assert final["score"] == 19
    assert final["max_score"] == 269
    assert final["status"] == "awaiting_review"
    assert len(final["items"]) == 6
    assert not final["comparable"]
    assert "SECRET" not in str(final)
    assert [i["status"] for i in final["items"]][-2:] == ["awaiting_human", "awaiting_human"]


@pytest.mark.asyncio
async def test_full_quota_snapshot_and_determinism(store, checker, monkeypatch):
    configure(store)
    for tier, meta in TIERS.items():
        for i in range(meta["quota"] + 2):
            store.put("tasks", task_record(tier, f"{tier}-{i}"))
    monkeypatch.setattr(ChatProvider, "complete", completion)
    engine = Engine(store, checker)
    a = engine.create(RunRequest(mode="full", seed=82))
    b = engine.create(RunRequest(mode="full", seed=82))
    assert len(a["items"]) == 246
    assert a["max_score"] == 1230 and a["comparable"]
    assert a["snapshot_sha256"] == b["snapshot_sha256"]
    for tier, meta in TIERS.items():
        assert sum(i["tier"] == tier for i in a["items"]) == meta["quota"]
    await engine.close()


@pytest.mark.asyncio
async def test_source_is_frozen_before_queued_execution(store, checker, monkeypatch):
    configure(store)
    source = {"id": "source", "text": "ORIGINAL_FROZEN_SOURCE", "title": "Original"}
    store.put("sources", source)
    task = task_record()
    task["imports"] = ["Mathlib.Data.Nat.Basic"]
    task["source_id"] = source["id"]
    store.put("tasks", task)
    seen = []

    async def observe(self, messages, max_tokens=4096):
        seen.extend(messages)
        return await completion(self, messages, max_tokens)

    monkeypatch.setattr(ChatProvider, "complete", observe)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(mode="smoke"))
    store.put("sources", {**source, "text": "MUTATED_SOURCE_AFTER_QUEUE"})
    await asyncio.gather(*list(engine.running.values()))
    assert "ORIGINAL_FROZEN_SOURCE" in str(seen)
    assert "MUTATED_SOURCE_AFTER_QUEUE" not in str(seen)
    assert "Immutable imports: ['Mathlib.Data.Nat.Basic']" in str(seen)
    assert store.get("runs", run["id"])["source_snapshots"]["source"]["text"] == source["text"]


def test_full_cannot_fill_missing_or_uncalibrated_tasks(store, checker):
    configure(store)
    for tier, meta in TIERS.items():
        for i in range(meta["quota"]):
            store.put("tasks", task_record(tier, f"{tier}-{i}", eligible=False))
    engine = Engine(store, checker)
    with pytest.raises(ValueError, match="Insufficient verified"):
        engine.create(RunRequest(mode="full"))


def test_duplicate_ids_and_unready_selection(store, checker):
    configure(store)
    store.put("tasks", task_record())
    engine = Engine(store, checker)
    with pytest.raises(ValueError, match="Duplicate"):
        engine.create(RunRequest(task_ids=["test-low", "test-low"]))
    with pytest.raises(ValueError, match="Every selected"):
        engine.create(RunRequest(task_ids=["missing"]))


def test_missing_declared_bundle_cannot_enter_a_run(store, checker):
    configure(store)
    task = task_record("xhigh")
    task["source_files"] = [{"path": "papers/missing.pdf"}]
    store.put("tasks", task)
    with pytest.raises(ValueError, match="incomplete declared source bundle"):
        Engine(store, checker).create(RunRequest(task_ids=[task["id"]]))


@pytest.mark.asyncio
async def test_changed_verification_image_is_not_comparable(store, checker, monkeypatch):
    configure(store)
    store.put("tasks", task_record())
    monkeypatch.setattr(ChatProvider, "complete", completion)

    async def changed_image(statement, proof, imports=None):
        return {"passed": True, "output": "test checker", "axioms": [], "image_id": "different-image"}

    monkeypatch.setattr(checker, "check", changed_image)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(max_attempts=1))
    await asyncio.gather(*list(engine.running.values()))
    final = store.get("runs", run["id"])
    assert not final["comparable"]
    assert final["infrastructure_errors"] == 1
    assert not final["items"][0]["kernel_passed"]


@pytest.mark.asyncio
async def test_failed_provider_usage_is_preserved(store, checker, monkeypatch):
    from leanbenchmark.providers import ProviderError

    configure(store)
    store.put("tasks", task_record())

    async def incomplete(self, messages, max_tokens=4096):
        raise ProviderError("Incomplete completion", metadata={
            "usage": {"total_tokens": 512}, "status": "incomplete",
            "request_parameters": {"max_output_tokens": 512},
        })

    monkeypatch.setattr(ChatProvider, "complete", incomplete)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(max_attempts=1))
    await asyncio.gather(*list(engine.running.values()))
    attempt = store.get("runs", run["id"])["items"][0]["attempts"][0]
    assert attempt["usage"]["total_tokens"] == 512
    assert attempt["request_parameters"]["max_output_tokens"] == 512
    assert attempt["provider_error"]["status"] == "incomplete"


def test_recovery_does_not_resume_spending(store, checker):
    store.put("runs", {"id": "interrupted-run", "status": "running", "comparable": True,
                       "items": [{"status": "queued"}]})
    Engine(store, checker).recover()
    assert store.get("runs", "interrupted-run")["status"] == "interrupted"
    assert not store.get("runs", "interrupted-run")["comparable"]


@pytest.mark.asyncio
async def test_cancel_before_execution_finishes_queued_record(store, checker):
    configure(store)
    store.put("tasks", task_record())
    engine = Engine(store, checker)
    run = engine.create(RunRequest())
    cancelled = await engine.cancel(run["id"])
    assert cancelled["status"] == "cancelled" and not cancelled["comparable"]
    assert cancelled["items"][0]["status"] == "cancelled"
    assert not engine.running


@pytest.mark.asyncio
async def test_runner_failure_terminates_unstarted_items(store, checker, monkeypatch):
    configure(store)
    store.put("tasks", task_record())

    async def unavailable():
        return {"available": False}

    monkeypatch.setattr(checker, "health", unavailable)
    engine = Engine(store, checker)
    run = engine.create(RunRequest())
    await asyncio.gather(*list(engine.running.values()))
    failed = store.get("runs", run["id"])
    assert failed["status"] == "error" and not failed["comparable"]
    assert failed["items"][0]["status"] == "error"


@pytest.mark.asyncio
async def test_token_budget_exhaustion_is_model_failure_not_infrastructure(store, checker, monkeypatch):
    from leanbenchmark.providers import ProviderError

    configure(store)
    store.put("tasks", task_record())

    async def exhausted(self, messages, max_tokens=4096):
        raise ProviderError("Token budget exhausted", metadata={
            "status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"},
            "usage": {"total_tokens": max_tokens},
        })

    monkeypatch.setattr(ChatProvider, "complete", exhausted)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(max_attempts=1))
    await asyncio.gather(*list(engine.running.values()))
    result = store.get("runs", run["id"])
    attempt = result["items"][0]["attempts"][0]
    assert attempt["budget_exhausted"] and not attempt["infrastructure_error"]
    assert result.get("infrastructure_errors", 0) == 0 and result["score"] == 0


@pytest.fixture
def client(tmp_path, checker, monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    app = create_app(tmp_path / "data", tmp_path / "Title", checker)
    with TestClient(app) as client:
        yield client


def test_api_settings_and_source_upload(client):
    store = client.app.state.store
    configure(store)
    assert "SECRET" not in client.get("/api/settings").text
    response = client.post("/api/sources", files={"file": ("paper.md", b"An original theorem and proof.")})
    assert response.status_code == 200
    assert response.json()["text_length"] > 0
    source_id = response.json()["id"]
    assert "original theorem" in client.get(f"/api/sources/{source_id}").json()["text"]
    assert "text" not in client.get("/api/sources").json()[0]
    assert client.post("/api/runs", json={"mode": "full"}).status_code == 409


def test_origin_and_dns_rebinding_protection(client):
    response = client.post("/api/daily/run", headers={"Origin": "https://malicious.invalid"})
    assert response.status_code == 403
    assert client.get("/api/settings", headers={"Host": "malicious.invalid"}).status_code == 400


def test_admin_token_enforced(client, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-secret-token")
    assert client.get("/api/settings").status_code == 401
    assert client.get("/api/settings", headers={"X-Admin-Token": "test-secret-token"}).status_code == 200


def test_target_curation_and_human_review_gate(client, monkeypatch):
    store = client.app.state.store
    configure(store)
    record = task_record("max")
    record["status"] = "candidate"
    store.put("tasks", record)
    response = client.post("/api/tasks/test-max/curate", json={
        "formal_statement": "forall n : Nat, n = n", "reference_proof": "",
        "reviewer_name": "Test fixture", "notes": "Test-only target; not mathematical calibration.",
        "approve": True, "difficulty_confirmed": False,
    })
    assert response.status_code == 200
    assert response.json()["verification"]["target_only"]
    assert not response.json()["full_eligible"]
    monkeypatch.setattr(ChatProvider, "complete", completion)
    run = client.post("/api/runs", json={"mode": "smoke", "task_ids": ["test-max"]}).json()
    for _ in range(100):
        detail = client.get("/api/runs/" + run["id"]).json()
        if detail["status"] == "awaiting_review":
            break
        time.sleep(0.01)
    item = detail["items"][0]
    assert item["kernel_passed"] and item["agent_verdict"] == "approve"
    assert detail["score"] == 0
    review = {"verdict": "approve", "reason": "Fixture review only, not a human scientific endorsement.",
              "reviewer_name": "Automated test"}
    response = client.post("/api/reviews/" + item["id"], json=review)
    assert response.status_code == 200 and response.json()["points"] == 50
    assert client.post("/api/reviews/" + item["id"], json=review).status_code == 409
    assert client.get("/api/runs/" + run["id"]).json()["score"] == 50


def test_import_never_trusts_claimed_ready(client):
    response = client.post("/api/tasks/import", json=task_record())
    assert response.status_code == 200
    assert response.json()["status"] == "candidate"
    assert not response.json()["verification"]


def test_rejection_does_not_need_a_passing_proof_and_cannot_be_auto_overridden(client):
    store = client.app.state.store
    record = task_record()
    record["reference_proof"] = "by bad"
    store.put("tasks", record)
    response = client.post(f"/api/tasks/{record['id']}/curate", json={
        "formal_statement": record["formal_statement"], "reference_proof": "by bad",
        "reviewer_name": "Curator", "notes": "Reject an invalid reference proof.",
        "approve": False,
    })
    assert response.status_code == 200 and response.json()["status"] == "rejected"
    assert response.json()["verification"] is None
    assert client.post(f"/api/tasks/{record['id']}/validate").status_code == 400
    assert client.post("/api/corpus/validate").json()["checked"] == 0
    assert store.get("tasks", record["id"])["status"] == "rejected"


def test_curation_forwards_changed_imports_to_the_checker(client, monkeypatch):
    task = task_record()
    client.app.state.store.put("tasks", task)
    imports = ["Mathlib.Data.Nat.Basic"]
    seen = []

    async def check(statement, proof, modules=None):
        seen.append(modules)
        return {"passed": True, "output": "test checker"}

    monkeypatch.setattr(client.app.state.engine.verifier, "check", check)
    response = client.post(f"/api/tasks/{task['id']}/curate", json={
        "formal_statement": task["formal_statement"], "reference_proof": task["reference_proof"],
        "imports": imports, "reviewer_name": "Curator", "notes": "Use precise pinned imports.",
    })
    assert response.status_code == 200 and response.json()["imports"] == imports
    assert seen == [imports]


@pytest.mark.asyncio
async def test_pending_validation_cannot_overwrite_a_curator_rejection(tmp_path, checker, monkeypatch):
    from leanbenchmark.domain import CurateRequest

    app = create_app(tmp_path / "data", tmp_path / "Title", checker)
    task = task_record()
    app.state.store.put("tasks", task)
    started, finish = asyncio.Event(), asyncio.Event()

    async def check(statement, proof, imports=None):
        started.set()
        await finish.wait()
        return {"passed": True, "output": "test checker"}

    monkeypatch.setattr(checker, "check", check)
    endpoints = {route.name: route.endpoint for route in app.routes if hasattr(route, "endpoint")}
    validation = asyncio.create_task(endpoints["validate_task"](task["id"]))
    await started.wait()
    rejection = asyncio.create_task(endpoints["curate"](task["id"], CurateRequest(
        formal_statement=task["formal_statement"], reviewer_name="Curator",
        notes="Reject while prior validation is pending.", approve=False,
    )))
    await asyncio.sleep(0)
    finish.set()
    await asyncio.gather(validation, rejection)
    assert app.state.store.get("tasks", task["id"])["status"] == "rejected"
