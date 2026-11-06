# Liouville's explicit transcendental numbers source bundle

This directory declares the complete core reading set for this fixed MAX task.
Every supported file under `papers/` is sent to the solver together; no paper
is replaced by an abstract or silently truncated excerpt. `task.json` and
`SOURCES.md` are evaluator metadata, not model input.

Downloaded files are private reading copies. The public repository keeps URLs,
roles and hashes, not third-party PDFs or source files without a verified grant.
A missing file makes the bundle incomplete and the task remains a candidate.

Declared core files:
- `papers/mathlib-formalization.lean`: Pinned Lean formalization source for the declared theorem (https://raw.githubusercontent.com/leanprover-community/mathlib4/0df444a360eaa60ab8c11dca51a86af692955474/Mathlib/NumberTheory/Transcendental/Liouville/LiouvilleNumber.lean)
- `papers/liouville-gallica-record.txt`: Full available bibliographic/source record for the 1844 note (https://gallica.bnf.fr/ark:/12148/bpt6k16388p/f442.item)

This is a declared core set, not a claim that every historical prerequisite
or every paper citing the theorem is included. External Lean 3 or standalone
projects are not silently converted into the pinned Lean 4 Mathlib baseline.

Additional candidate sources not included because retrieval failed:
- https://bibnum.education.fr/sites/default/files/LIOUVILLE_A_PROPOS_DES_NOMBRES_TRANSCENDANTS.pdf (retrieval timed out during the 2026-09-21 fetch; the complete Gallica source record and pinned formalization remain in the core set)
