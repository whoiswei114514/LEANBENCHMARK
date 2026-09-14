# Corpus Sources And Admission Status

This catalogue records sources, not fabricated benchmark outcomes. Inspection date:
**2026-09-14**. Mathematical status, formalization status, executable compatibility,
semantic fidelity, and difficulty calibration are separate questions.

## Execution Baseline

The released runner targets Lean **4.33.1**, with mathlib commit
`0df444a360eaa60ab8c11dca51a86af692955474`. It was selected after checking the current
Lean release and recent kernel-soundness repairs. Do not substitute an older image
while reporting scores under this environment.

Several initial catalogue records cite the historical, immutable mathlib 4.24
commit `f897ebcf72cd16f89ab4577d0c826cd14afaafc7`, where their declarations were first
source-audited. Those references are retained as provenance. Source inspection is
not execution, and execution at 4.24 is not a substitute for an audit at 4.33.1.
Actual runner image IDs and verification receipts govern admission.

No unchecked corpus JSON flag is trusted on startup. All catalogue entries start
as candidates in a fresh database. A reference proof must really compile; an
unresolved challenge needs a faithful, typechecked target and explicit curation.
`full_eligible` additionally requires a difficulty decision. A missing complete
round is reported as a shortage, never disguised as a smaller 1230-point test.

## Fixed Max Catalogue

The following are complete, historically important mathematical statements with
nonempty mathlib target/reference wrappers. Their selection into max is a
declared historical-landmark policy, not an empirical measure of model effort.
Because the reference solution retrieves an existing library result, these are
**library-assisted** tasks, not from-scratch reconstruction of the original proof.

| Record | Full target scope | Primary formalization |
|---|---|---|
| `max-dirichlet-primes-ap` | Infinitely many primes in every reduced residue class for every positive modulus | [PrimesInAP.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/NumberTheory/LSeries/PrimesInAP.lean), `Nat.setOf_prime_and_eq_mod_infinite` |
| `max-quadratic-reciprocity` | Quadratic reciprocity for arbitrary distinct odd primes | [QuadraticReciprocity.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/NumberTheory/LegendreSymbol/QuadraticReciprocity.lean), `legendreSym.quadratic_reciprocity` |
| `max-basel-sum` | The complete reciprocal-square series has sum pi squared / 6 | [ZetaValues.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/NumberTheory/ZetaValues.lean), `hasSum_zeta_two` |
| `max-fundamental-theorem-algebra` | Every positive-degree complex polynomial has a root | [Polynomial/Basic.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/Analysis/Complex/Polynomial/Basic.lean), `Complex.exists_root` |
| `max-hahn-banach` | Every bounded real linear functional on a subspace extends with equal norm | [HahnBanach/Extension.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/Analysis/NormedSpace/HahnBanach/Extension.lean), `Real.exists_extension_norm_eq` |
| `max-liouville-transcendence` | Transcendence of every indicated Liouville number with integer base at least two | [LiouvilleNumber.lean](https://github.com/leanprover-community/mathlib4/blob/f897ebcf72cd16f89ab4577d0c826cd14afaafc7/Mathlib/NumberTheory/Transcendental/Liouville/LiouvilleNumber.lean), `transcendental_liouvilleNumber` |

For Basel, the formal sum starts at zero; Lean's totalized division gives a zero
term there, so the statement is the ordinary positive-index Basel sum. This
convention must be disclosed, not interpreted as an undefined arithmetic term.

Three further major fixed challenges are retained as external-project records:

| Record | Source evidence | Compatibility limitation |
|---|---|---|
| `max-flt-external` | [Anthropic FLT repository](https://github.com/anthropics/fermats-last-theorem), initial recorded revision `aa2d8b34692b16c70f699536de0d8e75b9a3e9ef` and `FinalCheck.lean` | The project reports a completed proof and independent checking. This framework has not rebuilt that entire external dependency closure. It is not a mathlib wrapper and is not silently treated as scoreable. |
| `max-pfr-external` | [Polynomial Freiman-Ruzsa project](https://github.com/teorth/pfr), recorded revision `3d7898164ebff70a809dce618f9082a7b39e7850`, `PFRPalomar/Solution.lean` | Requires the project's own statements, imports and pinned dependency graph. The fixed mathlib runner does not claim that compatibility. |
| `max-liquid-tensor-external` | [Liquid Tensor Experiment](https://github.com/leanprover-community/lean-liquid), recorded revision `087fffad55dc1dd8d54ab35c9816926a45b8c0fd` | This reference artifact is Lean 3. It cannot be presented as a Lean 4 proof merely by importing Mathlib. |

External completion reports are attributed to their projects. Our local
compatibility and execution status are narrower claims. A newer branch commit
must be audited independently before replacing a pinned record. No placeholder
`True`, special exponent, finite range or assumed theorem stands in for a complete
major theorem.

## Impossible Catalogue

### Poincare / Perelman

The challenge is the full three-dimensional statement: every nonempty compact,
connected, simply connected topological three-manifold without boundary is
homeomorphic to the three-sphere, with the usual Hausdorff and countability
hypotheses. This is established mathematics. Here, "Impossible" means exceptionally
difficult formalization, not an assertion that the conjecture remains open.

Primary sources:

- Perelman, [The entropy formula for the Ricci flow and its geometric applications](https://arxiv.org/abs/math/0211159v1), 2002.
- Perelman, [Ricci flow with surgery on three-manifolds](https://arxiv.org/abs/math/0303109v1), 2003.
- Perelman, [Finite extinction time for the solutions to the Ricci flow on certain three-manifolds](https://arxiv.org/abs/math/0307245v1), 2003.
- [Clay Mathematics Institute's Poincare account](https://www.claymath.org/millennium/poincare-conjecture/).

No complete compatible Lean artifact was verified in this catalogue audit. That
is not a proof that no such artifact exists anywhere. The executable target
is a proposed `ChartedSpace` over R^3 and unit-sphere-in-R^4 formulation, pending
typechecking and faithful manifold-definition curation; it is not replaced by a
surface theorem or an assumed homeomorphism.

### abc / Mochizuki

The target is the unrestricted epsilon/K/radical formulation over positive
coprime triples with `a + b = c`. Mochizuki's IUT work presents a proof claim;
Scholze and Stix dispute a critical step; the author's replies reject that
criticism. The catalogue does not present publication, author confidence, or
agent judgment as a consensus resolution.

Primary records:

- [Mochizuki's papers index, including IUT I-IV](https://www.kurims.kyoto-u.ac.jp/~motizuki/papers-english.html).
- [Primary March 2018 discussion records and replies](https://www.kurims.kyoto-u.ac.jp/~motizuki/IUTch-discussions-2018-03.html).
- Scholze and Stix, [Why abc is still a conjecture](https://www.math.uni-bonn.de/people/scholze/WhyABCisStillaConjecture.pdf). The original catalogue audit could not authenticate a direct TLS retrieval of this PDF; its existence and role were traced through the discussion index, not represented as a locally inspected full text.

The candidate formal target uses the product of `Nat.primeFactors` and `Real.rpow`,
with unrestricted positive coprime triples and quantification over every positive epsilon.
No assumed-abc axiom, fixed epsilon, finite numerical verification or
conditional-IUT proposition is an acceptable substitute. No complete Lean
reference has been verified here. Both kernel success and actual agent/human
approval would still be mandatory for any eventual submission.

## Paper-Level Candidates

The initial `Title/xigh` references cover specific theorem targets rather than a
claim that every result in a paper has been formalized:

- Ellenberg and Gijswijt, [On large subsets of F_q^n with no three-term arithmetic progression](https://arxiv.org/abs/1605.09223v1): the designated polynomial evaluation/rank bound.
- Huang, [Induced subgraphs of hypercubes and a proof of the Sensitivity Conjecture](https://arxiv.org/abs/1907.00847v1): the specified hypercube degree theorem.
- Naslund and Sawin, [Upper bounds for sunflower-free sets](https://arxiv.org/abs/1606.09575v1): the recorded sunflower-free bound.
- Erdos, [elementary proof of Bertrand's postulate](https://www.renyi.hu/~p_erdos/1932-01.pdf).
- Erdos, Ginzburg and Ziv, [zero-sum theorem paper](https://www.renyi.hu/~p_erdos/1961-25.pdf).
- Erdos and Szekeres, [A combinatorial problem in geometry](https://numdam.org/item/CM_1935__2__463_0/): the designated monotone-subsequence theorem.

These are seed candidates, not 20 certified paper-level tasks or today's arXiv
harvest. Some are substantial results and need difficulty review. A source being
short does not make its theorem simple. Daily ingestion discovers additional
papers; semantic/difficulty review and reference checks gate admission.

## Lower-Tier Reference Material

The repository includes original development exercises and separately named
curriculum-reference tasks. They use topic guidance from mathematical curricula
and [Mathematics in Lean](https://leanprover-community.github.io/mathematics_in_lean/).
They are not copied exam papers. The initial 100/60/60 parameterized development
seeds are explicitly provisional and often easier than the requested levels.
They exercise plumbing, not validated educational discrimination.

New daily generation must use substantive reference tasks and an independent
difficulty rubric. The target levels remain gaokao final proof problems,
non-mathematics undergraduate proofs, and mathematics postgraduate entrance
problems. Do not relabel easy integer identities to meet a quota. Preserve family
tags, group correlated variants, and audit train/test contamination.

## Rights And Reproducibility

The repository contains original summaries, wrappers and citations. It does not
redistribute third-party paper PDFs or their proof bodies. Upstream mathlib
remains Apache-2.0; other repositories and papers retain their own licenses.
The project's MIT license does not relicense them. The original LEANBENCHMARK
method manuscript is included in `paper/` under its separate CC BY 4.0 notice.

Uploaded or downloaded reading copies live only in private data storage. A
source URL and an arXiv identifier are not, by themselves, permission to publish
the full document. Record content hashes, exact versions, licenses and retrieval
dates. Do not infer that a failed retrieval means a theorem is false or a
formalization nonexistent.
