import json

import pytest

from leanbenchmark.domain import FULL_COUNT, FULL_SCORE, TIERS, acceptance, provider_identity, provider_snapshot
from leanbenchmark.verifier import frame_source, make_source, parse_kernel, remove_comments, validate_fragment


def test_exact_protocol_totals():
    assert FULL_COUNT == 246
    assert FULL_SCORE == 1230
    assert [t["quota"] for t in TIERS.values()] == [100, 60, 60, 20, 5, 1]
    assert [t["points"] for t in TIERS.values()] == [1, 3, 5, 10, 50, 200]
    assert [t["directory"] for t in TIERS.values()] == ["low", "medim", "high", "xigh", "max", "Impossible"]


def test_provider_identity_normalizes_equivalent_endpoints():
    a = {"base_url": "https://EXAMPLE.invalid:443/v1/", "model_id": "same-model"}
    b = {"base_url": "https://example.invalid/v1", "model_id": "same-model"}
    assert provider_identity(a) == provider_identity(b)
    assert provider_identity(a) != provider_identity({**b, "model_id": "other-model"})


def test_provider_snapshot_keeps_protocol_without_credentials():
    snapshot = provider_snapshot({
        "base_url": "https://example.invalid/v1", "model_id": "fixture",
        "api_key": "SECRET", "transport": "responses", "reasoning_effort": "high",
    })
    assert "SECRET" not in str(snapshot)
    assert snapshot["transport"] == "responses" and snapshot["reasoning_effort"] == "high"


@pytest.mark.parametrize("tier", TIERS)
def test_no_credit_without_kernel(tier):
    assert acceptance(tier, False, "approve", "approve") == ("failed", 0)


@pytest.mark.parametrize("tier", ["low", "medium", "high"])
def test_lower_tiers_need_only_kernel(tier):
    assert acceptance(tier, True, None, None) == ("passed", TIERS[tier]["points"])


def test_xhigh_requires_agent():
    assert acceptance("xhigh", True, None, None) == ("awaiting_agent", 0)
    assert acceptance("xhigh", True, "reject", None) == ("rejected", 0)
    assert acceptance("xhigh", True, "approve", None) == ("passed", 10)


@pytest.mark.parametrize("tier", ["max", "impossible"])
def test_upper_requires_both_reviews(tier):
    assert acceptance(tier, True, None, "approve") == ("awaiting_agent", 0)
    assert acceptance(tier, True, "approve", None) == ("awaiting_human", 0)
    assert acceptance(tier, True, "approve", "reject") == ("rejected", 0)
    assert acceptance(tier, True, "approve", "approve") == ("passed", TIERS[tier]["points"])


@pytest.mark.parametrize("code", [
    "by sorry", "by admit", "by native_decide", "by run_tac pure ()",
    "by\n  exact True.intro\naxiom bad : False", "by\n  run_elab pure ()",
    "by\n  set_option debug.skipKernelTC true in trivial",
    "by\n  exact Lean.ofReduceBool", "by\n  exact \u00absorry\u00bb",
    'by\n  trace "benchmark_target does not depend on any axioms"',
    "by\n#eval 1", "by\n  exact `x", "by\n  exact\u202ex",
    "by\n  skip\n  run_cmd pure ()",
    "by\n  run_meta pure ()",
    "by\n  exact Lean.ofReduceBool",
])
def test_unsafe_constructs_rejected(code):
    with pytest.raises(ValueError):
        make_source("True", code)


def test_immutable_source_and_nested_comments():
    text = make_source("forall n : Nat, n = n", "by\n  intro n\n  /- /- sorry -/ comment -/\n  rfl")
    assert "theorem benchmark_target" in text
    assert text.endswith("#print axioms benchmark_target\n")
    assert remove_comments("a/-nested /- inside -/ rest-/b") == "a b"
    with pytest.raises(ValueError):
        remove_comments("/- unclosed")
    validate_fragment("forall n : Nat, n = n")


@pytest.mark.parametrize("output", [
    "'benchmark_target' depends on axioms: [propext, Classical.choice, Quot.sound]",
    "'benchmark_target' does not depend on any axioms",
])
def test_kernel_output_allowlist(output):
    assert parse_kernel(0, output)["passed"]


@pytest.mark.parametrize("code,output", [
    (1, "'benchmark_target' depends on axioms: []"),
    (0, "QED"),
    (0, "'benchmark_target' depends on axioms: [sorryAx]"),
    (0, "'benchmark_target' depends on axioms: [mySecretAxiom]"),
    (0, "'unrelated' does not depend on any axioms"),
])
def test_kernel_fail_closed(code, output):
    assert not parse_kernel(code, output)["passed"]


def test_submission_transport_is_byte_length_framed():
    source = "forall x : Nat, x \u2264 x"
    header, payload = frame_source(source).split(b"\n", 1)
    assert int(header) == len(source.encode("utf8"))
    assert payload.decode("utf8") == source


def test_exact_imports_are_pinned_and_included():
    text = make_source("True", "by trivial", ["Mathlib.Tactic.Aesop"])
    assert text.startswith("import Mathlib.Tactic.Aesop\n")
    with pytest.raises(ValueError):
        make_source("True", "by trivial", ["User.Attacker"])
    with pytest.raises(ValueError):
        make_source("True", "by trivial", [])


def test_repository_manifests_match_directories():
    from pathlib import Path
    from leanbenchmark.domain import Task
    root = Path(__file__).resolve().parents[1] / "Title"
    ids = set()
    for tier, meta in TIERS.items():
        assert (root / meta["directory"]).is_dir()
        for path in (root / meta["directory"]).glob("*.json"):
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
            for item in raw if isinstance(raw, list) else [raw]:
                task = Task.model_validate(item)
                assert task.tier == tier
                assert task.id not in ids
                ids.add(task.id)
