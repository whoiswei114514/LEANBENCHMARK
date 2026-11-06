# Liquid Tensor Experiment: Scholze's complete Ext-vanishing challenge (Lean 3) source bundle

This directory declares the complete core reading set for this fixed MAX task.
Every supported file under `papers/` is sent to the solver together; no paper
is replaced by an abstract or silently truncated excerpt. `task.json` and
`SOURCES.md` are evaluator metadata, not model input.

Downloaded files are private reading copies. The public repository keeps URLs,
roles and hashes, not third-party PDFs or source files without a verified grant.
A missing file makes the bundle incomplete and the task remains a candidate.

Declared core files:
- `papers/mathlib-formalization.lean`: Pinned Lean formalization source for the declared theorem (https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/README.md)
- `papers/analytic-geometry-lectures.pdf`: Complete source lecture notes for the challenge background (https://www.math.uni-bonn.de/people/scholze/Analytic.pdf)
- `papers/liquid-readme.md`: Pinned completion account and scope (https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/README.md)
- `papers/liquid-challenge.lean`: Pinned Lean 3 challenge declaration (https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/src/challenge.lean)
- `papers/liquid-leanpkg.toml`: Pinned Lean 3 dependency manifest (https://raw.githubusercontent.com/leanprover-community/lean-liquid/087fffad55dc1dd8d54ab35c9816926a45b8c0fd/leanpkg.toml)

This is a declared core set, not a claim that every historical prerequisite
or every paper citing the theorem is included. External Lean 3 or standalone
projects are not silently converted into the pinned Lean 4 Mathlib baseline.
