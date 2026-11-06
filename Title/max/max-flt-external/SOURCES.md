# Fermat's Last Theorem (September 2026 external Lean artifact) source bundle

This directory declares the complete core reading set for this fixed MAX task.
Every supported file under `papers/` is sent to the solver together; no paper
is replaced by an abstract or silently truncated excerpt. `task.json` and
`SOURCES.md` are evaluator metadata, not model input.

Downloaded files are private reading copies. The public repository keeps URLs,
roles and hashes, not third-party PDFs or source files without a verified grant.
A missing file makes the bundle incomplete and the task remains a candidate.

Declared core files:
- `papers/mathlib-formalization.lean`: Pinned Lean formalization source for the declared theorem (https://raw.githubusercontent.com/anthropics/fermats-last-theorem/aa2d8b34692b16c70f699536de0d8e75b9a3e9ef/FinalCheck.lean)
- `papers/wiles-modular-elliptic-curves.pdf`: Complete Wiles FLT paper (https://jontalle.web.engr.illinois.edu/uploads/537.F18/Papers/Public/Wiles-Fermat.95.pdf)
- `papers/taylor-wiles-hecke-algebras.pdf`: Complete Taylor-Wiles companion paper (https://virtualmath1.stanford.edu/~rltaylor/hecke.pdf)
- `papers/anthropic-final-check.lean`: Pinned external Lean completion check (https://raw.githubusercontent.com/anthropics/fermats-last-theorem/aa2d8b34692b16c70f699536de0d8e75b9a3e9ef/FinalCheck.lean)
- `papers/anthropic-readme.md`: Pinned external artifact build and scope record (https://raw.githubusercontent.com/anthropics/fermats-last-theorem/aa2d8b34692b16c70f699536de0d8e75b9a3e9ef/README.md)

This is a declared core set, not a claim that every historical prerequisite
or every paper citing the theorem is included. External Lean 3 or standalone
projects are not silently converted into the pinned Lean 4 Mathlib baseline.
