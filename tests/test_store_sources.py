import io
import zipfile

import pytest

from conftest import configure, task_record
from leanbenchmark.providers import ProviderError, extract_json, extract_proof
from leanbenchmark.sources import MAX_UPLOAD, extract_document


def test_keys_encrypted_and_redacted(store):
    configure(store)
    assert "SECRET" not in str(store.settings())
    assert b"SECRET" not in store.path.read_bytes()
    assert store.settings()["solver"]["has_key"]
    assert store.settings(secrets=True)["solver"]["api_key"] == "SECRET-SOLVER"
    payload = store.settings()
    payload["solver"]["api_key"] = ""
    store.save_settings(payload)
    assert store.settings(secrets=True)["solver"]["api_key"] == "SECRET-SOLVER"


def test_changing_endpoint_does_not_leak_old_key(store):
    configure(store)
    payload = store.settings()
    payload["solver"]["base_url"] = "https://other.invalid/v1"
    store.save_settings(payload)
    assert not store.settings()["solver"]["has_key"]


def test_roundtrip_and_allowlisted_table(store):
    task = task_record()
    store.put("tasks", task)
    assert store.get("tasks", task["id"]) == task
    assert len(store.list("tasks")) == 1
    assert (store.root / "Title" / "low" / "test-low.json").is_file()
    with pytest.raises(ValueError):
        store.list("settings; DROP TABLE tasks")


def test_bootstrap_never_trusts_catalog_ready(store, tmp_path):
    import json
    title = tmp_path / "Title"
    (title / "low").mkdir(parents=True)
    (title / "low" / "a.json").write_text(json.dumps(task_record()), encoding="utf8")
    store.bootstrap(title)
    assert store.get("tasks", "test-low")["status"] == "candidate"
    assert store.get("tasks", "test-low")["verification"] is None


def test_catalogue_updates_untouched_candidates_but_preserves_curators(store, tmp_path):
    import json
    title = tmp_path / "Title"
    folder = title / "low"
    folder.mkdir(parents=True)
    task = task_record()
    path = folder / "a.json"
    path.write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(title)
    task["title"] = "Upgraded reference"
    path.write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(title)
    assert store.get("tasks", task["id"])["title"] == "Upgraded reference"
    edited = store.get("tasks", task["id"])
    edited["title"], edited["curation"] = "Curator version", {"reviewer_name": "Actual operator"}
    store.put("tasks", edited)
    task["title"] = "New upstream title"
    path.write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(title)
    assert store.get("tasks", task["id"])["title"] == "Curator version"


@pytest.mark.parametrize("passed", [False, True])
def test_catalogue_changes_invalidate_uncurated_verification(store, tmp_path, passed):
    import json

    folder = tmp_path / "Title" / "low"
    folder.mkdir(parents=True)
    task = task_record()
    path = folder / "a.json"
    path.write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(folder.parent)
    old = store.get("tasks", task["id"])
    old["verification"] = {"passed": passed}
    old["status"] = "ready" if passed else "candidate"
    store.put("tasks", old)
    task["imports"] = ["Mathlib.Data.Nat.Basic"]
    path.write_text(json.dumps(task), encoding="utf8")
    store.bootstrap(folder.parent)
    updated = store.get("tasks", task["id"])
    assert updated["imports"] == ["Mathlib.Data.Nat.Basic"]
    assert updated["status"] == "candidate" and updated["verification"] is None


def test_plain_and_collection_reading_no_path_extraction(tmp_path):
    assert extract_document("paper.tex", b"\\begin{theorem} x=y") == "\\begin{theorem} x=y"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("../../outside.md", "Proof from a collection")
    assert "Proof from a collection" in extract_document("papers.zip", buf.getvalue())
    assert not (tmp_path.parent / "outside.md").exists()


def test_collection_rejects_unsupported_input_instead_of_claiming_completeness():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("readable.txt", "An accessible document")
        archive.writestr("missing.docx", "An unsupported document")
    with pytest.raises(ValueError, match="no partial input"):
        extract_document("collection.zip", buf.getvalue(), max_text=None)


def test_oversize_and_unsupported_sources():
    with pytest.raises(ValueError):
        extract_document("bad.exe", b"binary")
    with pytest.raises(ValueError):
        extract_document("large.txt", b"x" * (MAX_UPLOAD + 1))
    with pytest.raises(ValueError):
        extract_document("empty.txt", b" ")


def test_zip_bomb_bound():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("large.txt", "x" * (MAX_UPLOAD + 1))
    with pytest.raises(ValueError):
        extract_document("bomb.zip", buf.getvalue())


def test_provider_response_parsing():
    assert extract_proof("```lean\nby rfl\n```") == "by rfl"
    assert extract_json('```json\n{"verdict":"approve"}\n```') == {"verdict": "approve"}
    with pytest.raises(ProviderError):
        extract_json("sounds good")
    with pytest.raises(ProviderError):
        extract_json("true")
