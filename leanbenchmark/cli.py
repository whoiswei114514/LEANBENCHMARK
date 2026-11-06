from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import httpx

from .domain import Task
from .verifier import Verifier


async def validate_seeds(root: Path):
    checker = Verifier()
    results = []
    for path in sorted(root.glob("*/*.json")):
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        for item in raw if isinstance(raw, list) else [raw]:
            task = Task.model_validate(item)
            if task.reference_proof and task.formal_statement:
                result = await checker.check(task.formal_statement, task.reference_proof, task.imports)
                print(f"{'PASS' if result['passed'] else 'FAIL'} {task.id}", flush=True)
                if not result["passed"]:
                    print(result["output"][-2000:])
                results.append({"id": task.id, **result})
    print(json.dumps({"checked": len(results), "passed": sum(r["passed"] for r in results)}, indent=2))
    return 0 if results and all(r["passed"] for r in results) else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate-seeds", "validate-corpus", "daily"])
    parser.add_argument("--title", type=Path, default=Path("Title"))
    parser.add_argument("--url", default="http://127.0.0.1:18765")
    args = parser.parse_args()
    if args.command == "validate-seeds":
        raise SystemExit(asyncio.run(validate_seeds(args.title)))
    endpoint = "/api/corpus/validate" if args.command == "validate-corpus" else "/api/daily/run"
    import os
    response = httpx.post(args.url + endpoint, timeout=36_000,
                          headers={"X-Admin-Token": os.getenv("ADMIN_TOKEN", "")})
    response.raise_for_status()
    print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    main()
