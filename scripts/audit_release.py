"""Check the public file set for obvious secret or local-data leakage."""
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from leanbenchmark.domain import Task

root = Path(__file__).resolve().parents[1]
files = subprocess.check_output(
    ["git", "-c", f"safe.directory={root.as_posix()}", "ls-files",
     "--cached", "--others", "--exclude-standard", "-z"], cwd=root
).decode().split("\0")
secret = re.compile(r"(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,})")
problems, counts = [], Counter()
for name in sorted(set(files)):
    if not name:
        continue
    path = root / name
    parts = set(Path(name).parts)
    if parts.intersection({"node_modules", ".venv", "work", "data", "__pycache__"}):
        problems.append(f"Private/generated directory in release: {name}")
    if path.name == ".env" or path.suffix in {".sqlite3", ".sqlite", ".key"}:
        problems.append(f"Private file in release: {name}")
    if not path.is_file():
        continue
    if path.stat().st_size > 10_000_000:
        problems.append(f"Unexpected large file: {name}")
    if path.suffix not in {".pdf", ".png", ".jpg", ".jpeg", ".woff", ".woff2"}:
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        if secret.search(content):
            problems.append(f"Potential live credential in {name}; value redacted")
    if (Path(name).parts[0] == "Title" and path.suffix == ".json"
            and (len(Path(name).parts) == 3 or path.name == "task.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for raw in data if isinstance(data, list) else [data]:
            task = Task.model_validate(raw)
            counts[task.tier] += 1
print(json.dumps({
    "files_checked": len(set(files)) - 1, "catalogue_counts": counts,
    "problems": problems,
    "notice": "Catalogue inventory is not a claim of verified mathematical difficulty or full-run readiness.",
}, indent=2))
raise SystemExit(1 if problems else 0)

