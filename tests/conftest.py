import pytest

from leanbenchmark.domain import Task
from leanbenchmark.store import Store


class FakeVerifier:
    async def health(self):
        return {"available": True, "image_id": "test-double", "toolchain": "test-only"}

    async def check(self, statement, proof, imports=None):
        passed = "sorry" not in proof and "bad" not in proof
        return {"passed": passed, "output": "test checker", "axioms": [], "source_sha256": "test-only"}


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def checker():
    return FakeVerifier()


def task_record(tier="low", key=None, eligible=True):
    task = Task(
        id=key or f"test-{tier}", tier=tier, title="Test-only identity",
        statement="Fixture, not a real benchmark task.", formal_statement="forall n : Nat, n = n",
        reference_proof="by\n  intro n\n  rfl", status="ready", full_eligible=eligible,
    ).model_dump()
    task["verification"] = {"passed": True, "test_double": True}
    return task


def configure(store):
    store.save_settings({
        "solver": {"base_url": "https://solver.invalid/v1", "model_id": "fixture-solver", "api_key": "SECRET-SOLVER"},
        "reviewer": {"base_url": "https://reviewer.invalid/v1", "model_id": "fixture-reviewer", "api_key": "SECRET-REVIEWER"},
        "daily_enabled": False, "daily_hour_utc": 2, "daily_per_tier": 1, "arxiv_daily_limit": 1,
    })
