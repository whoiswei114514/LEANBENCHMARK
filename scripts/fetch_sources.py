"""Fetch the exact declared paper sets without publishing third-party reading copies."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from pypdf import PdfReader

from leanbenchmark.bundles import load_bundle
from leanbenchmark.domain import TIERS, now
from leanbenchmark.sources import MAX_UPLOAD


def fetch(client: httpx.Client, url: str) -> bytes:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Source URLs must use HTTPS without embedded credentials")
    for attempt in range(3):
        with client.stream("GET", url) as response:
            if response.status_code in (429, 503) and attempt < 2:
                retry = response.headers.get("Retry-After", "")
                time.sleep(min(120, int(retry) if retry.isdigit() else 15 * (attempt + 1)))
                continue
            response.raise_for_status()
            content = bytearray()
            for chunk in response.iter_bytes():
                content.extend(chunk)
                if len(content) > MAX_UPLOAD:
                    raise ValueError("Paper exceeds the 20 MiB per-file input limit")
            return bytes(content)
    raise ValueError("Source remained rate-limited; no partial document accepted")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title-dir", type=Path, default=Path("Title"))
    parser.add_argument("--tier", choices=list(TIERS))
    parser.add_argument("--task-id")
    parser.add_argument("--record-hashes", action="store_true",
                        help="Pin successfully retrieved file hashes and page counts in task.json")
    args = parser.parse_args()
    root = args.title_dir.resolve()
    report = {"created_at": now(), "bundles": [], "license_policy": "Reading copies; rights remain with owners"}
    failures = 0
    with httpx.Client(timeout=90, follow_redirects=True, headers={
        "User-Agent": "LEANBENCHMARK/0.1 (research source-bundle downloader)",
    }) as client:
        for taskpath in sorted(root.rglob("task.json")):
            task = json.loads(taskpath.read_text(encoding="utf-8-sig"))
            if args.tier and task["tier"] != args.tier:
                continue
            if args.task_id and task["id"] != args.task_id:
                continue
            result = {"task_id": task["id"], "files": []}
            for source in task.get("source_files", []):
                path = (taskpath.parent / source["path"]).resolve()
                if not path.is_relative_to(taskpath.parent.resolve()) or path.is_symlink():
                    raise ValueError("Manifest file escapes its bundle")
                entry = {"path": source["path"], "url": source.get("url")}
                try:
                    if not path.exists():
                        content = fetch(client, source["url"])
                    else:
                        content = path.read_bytes()
                    sha = hashlib.sha256(content).hexdigest()
                    if source.get("sha256") and sha != source["sha256"]:
                        raise ValueError("Hash mismatch; review the upstream version instead of replacing the pin")
                    if path.suffix.lower() == ".pdf":
                        if not content.startswith(b"%PDF"):
                            raise ValueError("Server did not return a PDF")
                        reader = PdfReader(io.BytesIO(content))
                        if reader.is_encrypted:
                            raise ValueError("Encrypted PDF is not an accessible input")
                        entry["pages"] = len(reader.pages)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if not path.exists():
                        path.write_bytes(content)
                    entry.update(status="downloaded", sha256=sha, bytes=len(content))
                    if args.record_hashes:
                        source.update(sha256=sha, bytes=len(content), retrieved_at=now())
                        if "pages" in entry:
                            source["pages"] = entry["pages"]
                    print(f"OK {task['id']}: {source['path']} ({len(content)} bytes)", flush=True)
                except (httpx.HTTPError, ValueError, OSError) as exc:
                    failures += 1
                    entry.update(status="missing-or-invalid", error=str(exc))
                    print(f"MISSING {task['id']}: {source['path']}: {type(exc).__name__}", flush=True)
                result["files"].append(entry)
                if "arxiv.org" in urlsplit(source.get("url", "")).netloc:
                    time.sleep(3.5)
            if args.record_hashes:
                taskpath.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            try:
                bundle = load_bundle(taskpath.parent, task)
                result.update(complete=True, document_count=bundle["document_count"],
                              text_length=bundle["text_length"], bundle_sha256=bundle["bundle_sha256"])
            except (ValueError, OSError) as exc:
                result.update(complete=False, error=str(exc))
                failures += 1
            report["bundles"].append(result)
            (taskpath.parent / "bundle-receipt.json").write_text(
                json.dumps(result, indent=2) + "\n", encoding="utf8",
            )
    reportpath = Path("work") / "source-fetch-report.json"
    reportpath.parent.mkdir(exist_ok=True)
    reportpath.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
