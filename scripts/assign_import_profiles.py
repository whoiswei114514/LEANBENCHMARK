"""Assign bounded Mathlib import profiles from pinned source paths and proof syntax."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from leanbenchmark.domain import TIERS, Task

ROOT = Path("Title")
TACTICS = {
    "ring": "Mathlib.Tactic.Ring",
    "linarith": "Mathlib.Tactic.Linarith",
    "nlinarith": "Mathlib.Tactic.Linarith",
    "norm_num": "Mathlib.Tactic.NormNum",
    "field_simp": "Mathlib.Tactic.FieldSimp",
    "positivity": "Mathlib.Tactic.Positivity",
    "aesop": "Mathlib.Tactic.Aesop",
    "continuity": "Mathlib.Tactic.Continuity",
    "interval_cases": "Mathlib.Tactic.IntervalCases",
    "polyrith": "Mathlib.Tactic.Polyrith",
    "linear_combination": "Mathlib.Tactic.LinearCombination",
}


def module_from_url(url: str) -> str | None:
    marker = "/Mathlib/"
    if marker not in url:
        return None
    path = unquote(urlsplit(url).path)
    path = path.split(marker, 1)[1]
    if not path.endswith(".lean"):
        return None
    return "Mathlib." + path[:-5].replace("/", ".")


def urls(task: dict) -> list[str]:
    source = task.get("source", {})
    values = [source.get("raw_url", ""), source.get("url", "")]
    values.extend(source.get("api_references", []))
    values.extend(task.get("api_references", []))
    for record in source.get("references", []):
        if isinstance(record, dict):
            values.append(record.get("url", ""))
    return [value for value in values if isinstance(value, str)]


def profile(task: dict) -> list[str]:
    statement = task.get("formal_statement", "")
    proof = task.get("reference_proof", "")
    corpus = statement + "\n" + proof
    modules: list[str] = []

    for url in urls(task):
        module = module_from_url(url)
        if module and module not in modules:
            modules.append(module)

    if "Nat" in corpus or "omega" in proof:
        modules.append("Mathlib.Data.Nat.Basic")
    if "Int" in corpus:
        modules.append("Mathlib.Data.Int.Basic")
    if "Real" in corpus:
        modules.append("Mathlib.Data.Real.Basic")
    if "Complex" in corpus:
        modules.append("Mathlib.Data.Complex.Basic")
    if "Finset" in corpus or "∑" in corpus or "sum" in corpus:
        modules.append("Mathlib.Algebra.BigOperators.Group.Finset.Basic")
    if "Set" in corpus:
        modules.append("Mathlib.Data.Set.Basic")

    for token, module in TACTICS.items():
        if re.search(r"\b" + re.escape(token) + r"\b", proof):
            modules.append(module)

    # A closed formal task must have at least one pinned module. External MAX
    # records with no Lean target remain intentionally non-executable.
    if not modules and task.get("formal_statement") and task.get("reference_proof"):
        modules.append("Mathlib.Data.Nat.Basic")
    result = []
    for module in modules:
        if module != "Mathlib" and module not in result:
            result.append(module)
    return result or ["Mathlib"]


def records():
    for tier, meta in TIERS.items():
        directory = ROOT / meta["directory"]
        for path in sorted(directory.glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
            yield path, raw
        for path in sorted(directory.glob("*/task.json")):
            yield path, json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changed = 0
    for path, raw in records():
        updated = False
        for task in raw if isinstance(raw, list) else [raw]:
            if not task.get("formal_statement") or not task.get("reference_proof"):
                continue
            imports = profile(task)
            Task.model_validate({**task, "imports": imports})
            if task.get("imports") != imports:
                changed += 1
                updated = True
                task["imports"] = imports
                task["import_profile"] = "pinned-path-and-proof-v1"
        if updated and not args.check:
            path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Import profiles {'checked' if args.check else 'assigned'}: {changed} records")


if __name__ == "__main__":
    main()
