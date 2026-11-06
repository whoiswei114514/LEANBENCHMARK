import asyncio
import json

import pytest

from conftest import configure, task_record
from leanbenchmark.daily import Daily
from leanbenchmark.providers import ChatProvider, ProviderError


@pytest.mark.asyncio
async def test_generation_requires_independent_semantics_and_difficulty(store, checker, monkeypatch):
    configure(store)
    store.put("tasks", task_record())

    async def completion(self, messages, max_tokens=4096):
        if "reviewer" in self.model_id:
            content = {"verdict": "approve", "scope_match": True, "vacuity_detected": False,
                       "reason": "Test-only semantic match.", "difficulty_match": False}
        else:
            content = [{"title": "New test", "statement": "Test-only source.",
                        "formal_statement": "forall n : Nat, n + 0 = n",
                        "imports": ["Mathlib.Data.Nat.Basic"],
                        "reference_proof": "by\n  intro n\n  omega"}]
        return {"content": json.dumps(content), "usage": {}, "model": self.model_id}

    monkeypatch.setattr(ChatProvider, "complete", completion)
    daily = Daily(store, checker)
    job = {"id": "job", "date": "2026-09-14", "added": [], "errors": []}
    await daily.generate(job, store.settings(secrets=True), "low", 1,
                         source={"id": "test-source", "title": "Original source", "text": "test source"})
    generated = store.get("tasks", job["added"][0])
    assert generated["status"] == "ready"
    assert not generated["full_eligible"]
    assert generated["verification"]["passed"]
    assert generated["imports"] == ["Mathlib.Data.Nat.Basic"]
    assert generated["source_id"] == "test-source"


@pytest.mark.asyncio
async def test_reviewer_failure_preserves_candidate(store, checker, monkeypatch):
    configure(store)

    async def completion(self, messages, max_tokens=4096):
        if "reviewer" in self.model_id:
            raise ProviderError("Reviewer unavailable")
        return {"content": json.dumps([{
            "title": "Test task", "statement": "Original exercise", "formal_statement": "True",
            "reference_proof": "by\n  trivial",
        }]), "model": self.model_id, "usage": {}}

    monkeypatch.setattr(ChatProvider, "complete", completion)
    job = {"id": "job", "date": "2026-09-14", "added": [], "errors": []}
    await Daily(store, checker).generate(job, store.settings(secrets=True), "low", 1,
                                        source={"id": "source", "title": "Test", "text": "test source"})
    assert not any(t["status"] == "ready" for t in store.list("tasks"))
    assert job["errors"]
    assert store.get("tasks", job["added"][0])["verification"]["passed"]


@pytest.mark.asyncio
async def test_fixed_tiers_never_generated(store, checker):
    configure(store)
    with pytest.raises(ValueError, match="Fixed"):
        await Daily(store, checker).generate({}, store.settings(secrets=True), "max", 5)


@pytest.mark.asyncio
async def test_daily_job_concurrency_and_recovery(store, checker):
    daily = Daily(store, checker)
    store.put("jobs", {"id": "previous", "status": "running"})
    with pytest.raises(ValueError, match="already running"):
        daily.start()
    daily.recover()
    assert store.get("jobs", "previous")["status"] == "interrupted"


@pytest.mark.asyncio
async def test_review_retry_after_provider_failure(store, checker, monkeypatch):
    from leanbenchmark.domain import RunRequest
    from leanbenchmark.engine import Engine
    from test_engine_api import completion as good_completion

    configure(store)
    store.put("tasks", task_record("xhigh"))

    async def first(self, messages, max_tokens=4096):
        if "reviewer" in self.model_id:
            raise ProviderError("Transient reviewer failure")
        return await good_completion(self, messages, max_tokens)

    monkeypatch.setattr(ChatProvider, "complete", first)
    engine = Engine(store, checker)
    run = engine.create(RunRequest(mode="smoke"))
    await asyncio.gather(*list(engine.running.values()))
    current = store.get("runs", run["id"])
    item = current["items"][0]
    assert item["status"] == "awaiting_agent" and current["score"] == 0
    monkeypatch.setattr(ChatProvider, "complete", good_completion)
    original_settings = store.settings()
    changed = store.settings()
    changed["reviewer"]["reasoning_effort"] = "high"
    store.save_settings(changed)
    with pytest.raises(ValueError, match="reasoning settings"):
        await engine.retry_agent(run["id"], item["id"])
    store.save_settings(original_settings)
    await engine.retry_agent(run["id"], item["id"])
    final = store.get("runs", run["id"])
    assert final["score"] == 10 and final["status"] == "completed"
    assert len(final["items"][0]["agent_review_history"]) == 2
    with pytest.raises(ValueError):
        await engine.retry_agent(run["id"], item["id"])

