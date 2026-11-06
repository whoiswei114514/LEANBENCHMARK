"""Load every input document in one task directory, without silent truncation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .domain import digest, now
from .sources import MAX_UPLOAD, TEXT_SUFFIXES, extract_document

RESERVED = {
    "task.json", "verification.json", "bundle-receipt.json", "SOURCES.md",
    "sources.json", "bundle-manifest.json",
}
EVALUATOR_DIRECTORIES = {"review"}
INPUT_SUFFIXES = TEXT_SUFFIXES | {".pdf", ".lean"}
MAX_BUNDLE_BYTES = 200 * 1024 * 1024


def load_bundle(directory: Path, task: dict) -> dict:
    directory = directory.resolve()
    declared = {}
    for record in task.get("source_files", []):
        relative = record["path"]
        target = (directory / relative).resolve()
        if not target.is_relative_to(directory) or Path(relative).is_absolute():
            raise ValueError("Bundle manifest escapes the task directory")
        if not target.is_file():
            raise ValueError(f"Missing required bundle input: {relative}")
        declared[relative.replace("\\", "/")] = record
    documents, total = [], 0
    for path in sorted(directory.rglob("*"), key=lambda p: p.relative_to(directory).as_posix()):
        relative_path = path.relative_to(directory)
        if relative_path.parts[0] in EVALUATOR_DIRECTORIES:
            continue
        if path.is_symlink():
            raise ValueError("Symlinks are not permitted in source bundles")
        if (not path.is_file() or (path.parent == directory and path.name in RESERVED)
                or any(p.startswith(".") for p in relative_path.parts)):
            continue
        if path.suffix.lower() not in INPUT_SUFFIXES:
            raise ValueError(f"Unsupported bundle file, not silently skipped: {path.name}")
        resolved = path.resolve()
        if not resolved.is_relative_to(directory):
            raise ValueError("Bundle path escapes its directory")
        size = path.stat().st_size
        total += size
        if size > MAX_UPLOAD or total > MAX_BUNDLE_BYTES:
            raise ValueError("Bundle exceeds the declared input-byte budget; no partial input was accepted")
        content = path.read_bytes()
        relative = path.relative_to(directory).as_posix()
        sha = hashlib.sha256(content).hexdigest()
        meta = declared.get(relative, {})
        if meta.get("sha256") and meta["sha256"] != sha:
            raise ValueError(f"Bundle content hash changed: {relative}")
        filename = path.name + ".txt" if path.suffix == ".lean" else path.name
        try:
            text = extract_document(filename, content, max_text=None)
        except Exception as exc:
            raise ValueError(f"Cannot completely extract bundle input: {relative} ({type(exc).__name__})") from exc
        documents.append({
            "path": relative, "raw_sha256": sha, "byte_length": size,
            "text": text, "text_sha256": hashlib.sha256(text.encode("utf8")).hexdigest(),
            "text_length": len(text), "url": meta.get("url"), "license": meta.get("license", "operator-provided"),
        })
    if not documents:
        raise ValueError("Task folder has no input documents")
    missing = set(declared) - {document["path"] for document in documents}
    if missing:
        raise ValueError("Manifest input was not included: " + ", ".join(sorted(missing)))
    manifest = [{k: v for k, v in document.items() if k != "text"} for document in documents]
    text = "\n\n".join(
        f"BEGIN DOCUMENT {document['path']}\n"
        f"SHA256 {document['raw_sha256']}\n"
        f"{document['text']}\nEND DOCUMENT {document['path']}"
        for document in documents
    )
    bundle_hash = digest(manifest)
    return {
        "id": "bundle-" + task["id"] + "-" + bundle_hash[:12],
        "title": task["title"], "kind": "task-directory", "uploaded_at": now(),
        "text": text, "text_length": len(text), "byte_length": total,
        "documents": manifest, "document_count": len(documents),
        "bundle_sha256": bundle_hash, "content_sha256": digest(text),
        "bundle_complete": True, "extraction_truncated": False,
        "license": "Per-document licenses in the frozen manifest; no blanket redistribution permission.",
        "input_policy": "All supported paper/input files recursively included; root task metadata, source manifests, verification receipts and review/ artifacts are evaluator-only.",
        "manifest_json": json.dumps(manifest, ensure_ascii=False),
    }
