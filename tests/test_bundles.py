import hashlib
import json

import pytest

from conftest import task_record
from leanbenchmark.bundles import load_bundle, validate_task_source
from leanbenchmark.sources import extract_document


def test_entire_folder_and_reserved_evaluator_files(tmp_path):
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "one.txt").write_text("First paper", encoding="utf8")
    long_text = "Second paper\n" + "mathematics " * 30_000 + "THE FINAL PAGE"
    (tmp_path / "papers" / "two.txt").write_bytes(long_text.encode("utf8"))
    (tmp_path / "task.json").write_text('{"reference_proof":"SECRET ANSWER"}', encoding="utf8")
    (tmp_path / "verification.json").write_text("SECRET RECEIPT", encoding="utf8")
    (tmp_path / "bundle-receipt.json").write_text("SECRET RECEIPT", encoding="utf8")
    (tmp_path / "SOURCES.md").write_text("SECRET CURATOR NOTES", encoding="utf8")
    (tmp_path / "review").mkdir()
    (tmp_path / "review" / "page.png").write_bytes(b"private rendered page")
    bundle = load_bundle(tmp_path, task_record())
    assert bundle["document_count"] == 2
    assert long_text in bundle["text"]
    assert "SECRET" not in bundle["text"]
    assert bundle["bundle_complete"] and not bundle["extraction_truncated"]
    assert bundle["documents"][1]["text_length"] == len(long_text)
    changed = bundle["bundle_sha256"]
    (tmp_path / "papers" / "two.txt").write_text(long_text + " changed", encoding="utf8")
    assert load_bundle(tmp_path, task_record())["bundle_sha256"] != changed


def test_no_truncation_in_complete_extraction():
    text = "x" * 400_000 + "final"
    assert extract_document("long.txt", text.encode(), max_text=None) == text


def test_source_bundle_is_bound_to_the_task_manifest(tmp_path):
    task = task_record()
    (tmp_path / "paper.txt").write_text("Complete source", encoding="utf8")
    task["source_files"] = [{"path": "paper.txt"}]
    source = load_bundle(tmp_path, task)
    task["source_bundle"] = {"sha256": source["bundle_sha256"], "complete": True}
    validate_task_source(task, source)
    with pytest.raises(ValueError, match="frozen manifest"):
        validate_task_source(task, {**source, "bundle_sha256": "changed"})
    with pytest.raises(ValueError, match="content hash"):
        validate_task_source(task, {**source, "text": "changed source"})


@pytest.mark.parametrize("source", [
    {"text": "Partial document", "extraction_truncated": True},
    {"text": "Only an abstract", "kind": "arxiv-abstract"},
])
def test_incomplete_research_sources_are_not_admitted(source):
    with pytest.raises(ValueError):
        validate_task_source(task_record("xhigh"), source)


def test_declared_documents_cannot_be_missing_or_replaced(tmp_path):
    task = task_record()
    task["source_files"] = [{"path": "paper.txt", "sha256": hashlib.sha256(b"paper").hexdigest()}]
    with pytest.raises(ValueError, match="Missing required"):
        load_bundle(tmp_path, task)
    (tmp_path / "paper.txt").write_bytes(b"replacement")
    with pytest.raises(ValueError, match="hash changed"):
        load_bundle(tmp_path, task)
    (tmp_path / "paper.txt").write_bytes(b"paper")
    assert load_bundle(tmp_path, task)["document_count"] == 1


def test_bundle_rejects_traversal_and_unsupported_files(tmp_path):
    task = task_record()
    task["source_files"] = [{"path": "../outside.txt"}]
    with pytest.raises(ValueError, match="escapes"):
        load_bundle(tmp_path, task)
    (tmp_path / "unreadable.bin").write_bytes(b"binary")
    with pytest.raises(ValueError, match="Unsupported bundle"):
        load_bundle(tmp_path, task_record())


def test_nested_json_is_an_input_not_a_root_evaluator_record(tmp_path):
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "task.json").write_text('{"paper_data":1}', encoding="utf8")
    assert "paper_data" in load_bundle(tmp_path, task_record())["text"]


def test_bootstrap_directory_sources_and_incomplete_fail_closed(store, tmp_path):
    title = tmp_path / "Title"
    folder = title / "low" / "bundle"
    folder.mkdir(parents=True)
    task = task_record()
    task["source_files"] = [{"path": "paper.txt"}]
    (folder / "task.json").write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(title)
    assert not store.get("tasks", task["id"])["full_eligible"]
    assert "Missing" in store.get("tasks", task["id"])["bundle_error"]
    (folder / "paper.txt").write_text("complete paper", encoding="utf8")
    store.bootstrap(title)
    stored = store.get("tasks", task["id"])
    assert stored["source_bundle"]["complete"]
    assert stored["source_bundle"]["document_count"] == 1
    assert "complete paper" in store.get("sources", stored["source_id"])["text"]
