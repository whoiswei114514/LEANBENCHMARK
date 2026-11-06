# Qualitative Roth theorem for dense subsets of integer intervals

Every positive density has a threshold N such that every subset A of {0,...,n-1}, n >= N, of size at least density*n contains a nontrivial three-term arithmetic progression. ThreeAPFree is mathlib's predicate excluding such progressions; its negation is the entire conclusion, not just a repeated-point progression.

Claim locator: Theorem 4, p. 9:5; Section 5, roth, p. 9:15

Scope: Zero-based interval is a translation of the paper's one-based interval. No quantitative logarithmic Roth bound is claimed.

Paper family: `dillies-mehta2022`. This task is correlated with other tasks carrying that tag.

Read `sources.json` and every complete file listed there. Only the original summary and the manifests may be published without checking each paper's license. Image-only scans must be rendered/OCR'd, never treated as empty context.

Target: Lean `v4.33.1`, mathlib `0df444a360eaa60ab8c11dca51a86af692955474`, `import Mathlib` only. The `by` reference is library-assisted. Neither compilation nor a model run is claimed by this folder.
