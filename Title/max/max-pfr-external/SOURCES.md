# Polynomial Freiman-Ruzsa theorem in characteristic two (external project) source bundle

This directory declares the complete core reading set for this fixed MAX task.
Every supported file under `papers/` is sent to the solver together; no paper
is replaced by an abstract or silently truncated excerpt. `task.json` and
`SOURCES.md` are evaluator metadata, not model input.

Downloaded files are private reading copies. The public repository keeps URLs,
roles and hashes, not third-party PDFs or source files without a verified grant.
A missing file makes the bundle incomplete and the task remains a candidate.

Declared core files:
- `papers/mathlib-formalization.lean`: Pinned Lean formalization source for the declared theorem (https://raw.githubusercontent.com/teorth/pfr/3d7898164ebff70a809dce618f9082a7b39e7850/PFRPalomar/Solution.lean)
- `papers/pfr-paper.pdf`: Complete Polynomial Freiman-Ruzsa paper (https://arxiv.org/pdf/2311.05762)
- `papers/pfr-solution.lean`: Pinned external Lean solution module (https://raw.githubusercontent.com/teorth/pfr/3d7898164ebff70a809dce618f9082a7b39e7850/PFRPalomar/Solution.lean)
- `papers/pfr-readme.md`: Pinned project scope and dependency record (https://raw.githubusercontent.com/teorth/pfr/3d7898164ebff70a809dce618f9082a7b39e7850/README.md)

This is a declared core set, not a claim that every historical prerequisite
or every paper citing the theorem is included. External Lean 3 or standalone
projects are not silently converted into the pinned Lean 4 Mathlib baseline.
