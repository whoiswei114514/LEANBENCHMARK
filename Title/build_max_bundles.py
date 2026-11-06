"""Declare complete core reading bundles for every fixed MAX catalogue task.

Third-party reading copies are private and ignored by Git. Public task files
contain URLs, roles and, after fetching, byte hashes. A bundle is complete only
for its explicitly declared core set; it is not a claim to contain every
prerequisite ever published about a theorem.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PIN = "0df444a360eaa60ab8c11dca51a86af692955474"
OLD = "f897ebcf72cd16f89ab4577d0c826cd14afaafc7"


def formal_source(task: dict) -> dict:
    raw = task.get("source", {}).get("raw_url", "").replace(OLD, PIN)
    if task["id"] == "max-hahn-banach":
        raw = f"https://raw.githubusercontent.com/leanprover-community/mathlib4/{PIN}/Mathlib/Analysis/LocallyConvex/HahnBanach.lean"
    if not raw:
        raise ValueError(f"Missing pinned formalization URL for {task['id']}")
    return {
        "path": "papers/mathlib-formalization.lean",
        "url": raw,
        "license": "Mathlib Apache-2.0; local reading copy is private input until rights are audited.",
        "role": "Pinned Lean formalization source for the declared theorem",
    }


CORE: dict[str, list[dict]] = {
    "max-basel-sum": [
        {"path": "papers/euler-reciprocal-sums.pdf", "url": "https://arxiv.org/pdf/math/0506415", "license": "Public author translation; redistribution rights not inferred.", "role": "Complete translation of Euler's reciprocal-sums memoir"},
    ],
    "max-dirichlet-primes-ap": [
        {"path": "papers/dirichlet-translation.pdf", "url": "https://sites.math.rutgers.edu/~sg1108/Dirichlet.pdf", "license": "Public translation/reading copy; redistribution rights not inferred.", "role": "Complete translated Dirichlet memoir"},
        {"path": "papers/dirichlet-lecture-notes.pdf", "url": "https://math.mit.edu/classes/18.785/2025/LectureNotes18.pdf", "license": "Institutional lecture notes; redistribution rights not inferred.", "role": "Complete modern proof exposition"},
    ],
    "max-quadratic-reciprocity": [
        {"path": "papers/gauss-reciprocity-history.pdf", "url": "https://www.numdam.org/item/JMPA_1859_2_4__401_0.pdf", "license": "NUMDAM public scan; rights remain with source/publisher.", "role": "Complete historical analysis of Gauss's first proof"},
    ],
    "max-fundamental-theorem-algebra": [
        {"path": "papers/gauss-ft-algebra-dissertation-corrected.pdf", "url": "https://assets.nationbuilder.com/laroucheorganization/pages/7747/attachments/original/1755275954/Gauss_PhD_Dissertation_%28corrected%29.pdf?1755275954=", "license": "Public reading copy; redistribution rights not inferred.", "role": "Complete corrected translated Gauss dissertation reading copy"},
    ],
    "max-hahn-banach": [
        {"path": "papers/hahn-banach-isabelle-formal-proof.pdf", "url": "https://isabelle.in.tum.de/library/HOL/HOL-Hahn_Banach/document.pdf", "license": "Isabelle distribution documentation; consult upstream license before redistribution.", "role": "Complete formal proof document and dependency exposition"},
        {"path": "papers/hahn-banach-isabelle-outline.pdf", "url": "https://isabelle.in.tum.de/library/HOL/HOL-Hahn_Banach/outline.pdf", "license": "Isabelle distribution documentation; consult upstream license before redistribution.", "role": "Complete formal development outline"},
    ],
    "max-liouville-transcendence": [
        {"path": "papers/liouville-gallica-record.txt", "url": "https://gallica.bnf.fr/ark:/12148/bpt6k16388p/f442.item", "license": "Gallica catalogue/text record; rights remain with BnF and original publisher.", "role": "Full available bibliographic/source record for the 1844 note"},
    ],
    "max-flt-external": [
        {"path": "papers/wiles-modular-elliptic-curves.pdf", "url": "https://jontalle.web.engr.illinois.edu/uploads/537.F18/Papers/Public/Wiles-Fermat.95.pdf", "license": "Public author/institution reading copy; private input, redistribution rights not inferred.", "role": "Complete Wiles FLT paper"},
        {"path": "papers/taylor-wiles-hecke-algebras.pdf", "url": "https://virtualmath1.stanford.edu/~rltaylor/hecke.pdf", "license": "Author-hosted reading copy; private input, redistribution rights not inferred.", "role": "Complete Taylor-Wiles companion paper"},
        {"path": "papers/anthropic-final-check.lean", "url": "https://raw.githubusercontent.com/anthropics/fermats-last-theorem/aa2d8b34692b16c70f699536de0d8e75b9a3e9ef/FinalCheck.lean", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned external Lean completion check"},
        {"path": "papers/anthropic-readme.md", "url": "https://raw.githubusercontent.com/anthropics/fermats-last-theorem/aa2d8b34692b16c70f699536de0d8e75b9a3e9ef/README.md", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned external artifact build and scope record"},
    ],
    "max-pfr-external": [
        {"path": "papers/pfr-paper.pdf", "url": "https://arxiv.org/pdf/2311.05762", "license": "arXiv author manuscript; private reading copy, redistribution rights not inferred.", "role": "Complete Polynomial Freiman-Ruzsa paper"},
        {"path": "papers/pfr-solution.lean", "url": "https://raw.githubusercontent.com/teorth/pfr/3d7898164ebff70a809dce618f9082a7b39e7850/PFRPalomar/Solution.lean", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned external Lean solution module"},
        {"path": "papers/pfr-readme.md", "url": "https://raw.githubusercontent.com/teorth/pfr/3d7898164ebff70a809dce618f9082a7b39e7850/README.md", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned project scope and dependency record"},
    ],
    "max-liquid-tensor-external": [
        {"path": "papers/analytic-geometry-lectures.pdf", "url": "https://www.math.uni-bonn.de/people/scholze/Analytic.pdf", "license": "Author-hosted lecture notes; private reading copy, redistribution rights not inferred.", "role": "Complete source lecture notes for the challenge background"},
        {"path": "papers/liquid-readme.md", "url": "https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/README.md", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned completion account and scope"},
        {"path": "papers/liquid-challenge.lean", "url": "https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/src/challenge.lean", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned Lean 3 challenge declaration"},
        {"path": "papers/liquid-leanpkg.toml", "url": "https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/leanpkg.toml", "license": "Upstream repository license governs; private reading copy until audited.", "role": "Pinned Lean 3 dependency manifest"},
    ],
}

UNAVAILABLE = {
    "max-basel-sum": [
        "https://kirkmcd.princeton.edu/17centurymaths/contents/euler/e736.pdf (retrieval host unavailable during the 2026-09-21 fetch; the complete arXiv translation remains in the core set)",
    ],
    "max-liouville-transcendence": [
        "https://bibnum.education.fr/sites/default/files/LIOUVILLE_A_PROPOS_DES_NOMBRES_TRANSCENDANTS.pdf (retrieval timed out during the 2026-09-21 fetch; the complete Gallica source record and pinned formalization remain in the core set)",
    ],
}


def write_scope(folder: Path, task: dict, records: list[dict]) -> None:
    lines = [
        f"# {task['title']} source bundle", "",
        "This directory declares the complete core reading set for this fixed MAX task.",
        "Every supported file under `papers/` is sent to the solver together; no paper",
        "is replaced by an abstract or silently truncated excerpt. `task.json` and",
        "`SOURCES.md` are evaluator metadata, not model input.", "",
        "Downloaded files are private reading copies. The public repository keeps URLs,",
        "roles and hashes, not third-party PDFs or source files without a verified grant.",
        "A missing file makes the bundle incomplete and the task remains a candidate.", "",
        "Declared core files:",
    ]
    lines.extend(f"- `{r['path']}`: {r['role']} ({r['url']})" for r in records)
    lines.extend(["", "This is a declared core set, not a claim that every historical prerequisite",
                  "or every paper citing the theorem is included. External Lean 3 or standalone",
                  "projects are not silently converted into the pinned Lean 4 Mathlib baseline."])
    if task["id"] in UNAVAILABLE:
        lines.extend(["", "Additional candidate sources not included because retrieval failed:"])
        lines.extend(f"- {item}" for item in UNAVAILABLE[task["id"]])
    (folder / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for task_id, extras in CORE.items():
        path = ROOT / "max" / task_id / "task.json"
        task = json.loads(path.read_text(encoding="utf-8-sig"))
        formal = formal_source(task)
        records = [formal, *extras]
        if args.check:
            assert task.get("source_files"), task_id
            assert (path.parent / "SOURCES.md").is_file(), task_id
        else:
            task["source_files"] = [dict(r) for r in records]
            task["source_set_scope"] = (
                "Complete declared core set: pinned formalization source plus every paper, "
                "formal artifact and background document listed in source_files. Historical "
                "prerequisites outside this set are not silently claimed."
            )
            if task["id"] in UNAVAILABLE:
                task["source_retrieval_notes"] = UNAVAILABLE[task["id"]]
            else:
                task.pop("source_retrieval_notes", None)
            task["tags"] = sorted(set(task.get("tags", [])) | {"paper-bundle", "whole-folder-input"})
            task["readiness_notes"] = task.get("readiness_notes", "") + (
                " Full MAX source bundle is declared and must be downloaded and hash-checked "
                "before semantic or human admission; paper completeness is separate from Lean proof readiness."
            )
            path.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            write_scope(path.parent, task, records)
    print(f"MAX bundle declarations {'checked' if args.check else 'written'}: {len(CORE)}")


if __name__ == "__main__":
    main()
