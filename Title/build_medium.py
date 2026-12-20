"""Generate 90 original medium candidates, without running or claiming Lean verification.

SPDX-License-Identifier: LicenseRef-MITNC-1.0
Only this generator and Title/medim/bench-*.json are owned by this contribution.
Use the repository Python environment and -B; no Docker or Lean process is launched.
The source audit fetches the exact pinned primary sources into memory, never a cache.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import textwrap
import time
from urllib.request import Request, urlopen

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
OUT = ROOT / "medim"
REV = "0df444a360eaa60ab8c11dca51a86af692955474"
LEAN = "4.33.1"
RAW = f"https://raw.githubusercontent.com/leanprover-community/mathlib4/{REV}/"
BLOB = f"https://github.com/leanprover-community/mathlib4/blob/{REV}/"
sys.path.insert(0, str(REPO))

from leanbenchmark.domain import Task  # noqa: E402
from leanbenchmark.verifier import validate_fragment  # noqa: E402


# An anchor can be a declaration, a generated alias, or an explicit upstream use.
# This is a source-presence audit, NOT an elaboration or kernel receipt.
API = {
    "power_derivative": (
        "Mathlib/Analysis/Calculus/Deriv/Pow.lean",
        "theorem hasDerivAt_pow",
        ["hasDerivAt_pow"],
        "declaration",
    ),
    "exp_derivative": (
        "Mathlib/Analysis/SpecialFunctions/ExpDeriv.lean",
        "theorem hasDerivAt_exp (x : \u211d)",
        ["Real.hasDerivAt_exp"],
        "declaration",
    ),
    "chain": (
        "Mathlib/Analysis/Calculus/Deriv/Comp.lean",
        "theorem HasDerivAt.comp ",
        ["HasDerivAt.comp"],
        "declaration",
    ),
    "product": (
        "Mathlib/Analysis/Calculus/Deriv/Mul.lean",
        "theorem HasDerivAt.mul ",
        ["HasDerivAt.mul"],
        "declaration",
    ),
    "quotient": (
        "Mathlib/Analysis/Calculus/Deriv/Inv.lean",
        "theorem HasDerivAt.div ",
        ["HasDerivAt.div"],
        "declaration",
    ),
    "add_constant": (
        "Mathlib/Analysis/Calculus/Deriv/Add.lean",
        "HasDerivAt.add_const",
        ["HasDerivAt.add_const"],
        "alias",
    ),
    "log_derivative": (
        "Mathlib/Analysis/SpecialFunctions/Log/Deriv.lean",
        "theorem HasDerivAt.log ",
        ["HasDerivAt.log"],
        "declaration",
    ),
    "integral_power": (
        "Mathlib/Analysis/SpecialFunctions/Integrals/Basic.lean",
        "theorem integral_pow ",
        ["intervalIntegral.integral_pow"],
        "declaration",
    ),
    "integral_exp": (
        "Mathlib/Analysis/SpecialFunctions/Integrals/Basic.lean",
        "theorem integral_exp ",
        ["intervalIntegral.integral_exp"],
        "declaration",
    ),
    "integral_sin": (
        "Mathlib/Analysis/SpecialFunctions/Integrals/Basic.lean",
        "theorem integral_sin ",
        ["intervalIntegral.integral_sin"],
        "declaration",
    ),
    "integral_cos": (
        "Mathlib/Analysis/SpecialFunctions/Integrals/Basic.lean",
        "theorem integral_cos ",
        ["intervalIntegral.integral_cos"],
        "declaration",
    ),
    "continuous_integrable": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem Continuous.intervalIntegrable",
        ["Continuous.intervalIntegrable"],
        "declaration",
    ),
    "integral_adjacent": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem integral_add_adjacent_intervals (",
        ["intervalIntegral.integral_add_adjacent_intervals"],
        "declaration",
    ),
    "integral_mono": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem integral_mono_on (",
        ["intervalIntegral.integral_mono_on"],
        "declaration",
    ),
    "integral_const": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem integral_const [",
        ["intervalIntegral.integral_const"],
        "declaration",
    ),
    "integral_add": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem integral_add (",
        ["intervalIntegral.integral_add"],
        "declaration",
    ),
    "integral_scale": (
        "Mathlib/MeasureTheory/Integral/IntervalIntegral/Basic.lean",
        "theorem integral_const_mul ",
        ["intervalIntegral.integral_const_mul"],
        "declaration",
    ),
    "limit_power": (
        "Mathlib/Topology/Algebra/Monoid.lean",
        "theorem Filter.Tendsto.pow ",
        ["Filter.Tendsto.pow"],
        "declaration",
    ),
    "limit_add": (
        "Mathlib/Topology/Algebra/Monoid/Defs.lean",
        "theorem Filter.Tendsto.mul ",
        ["Filter.Tendsto.add"],
        "to_additive-generated from Filter.Tendsto.mul",
    ),
    "geometric_limit": (
        "Mathlib/Analysis/SpecificLimits/Normed.lean",
        "theorem tendsto_pow_atTop_nhds_zero_of_abs_lt_one",
        ["tendsto_pow_atTop_nhds_zero_of_abs_lt_one"],
        "declaration",
    ),
    "squeeze": (
        "Mathlib/Topology/Order/Basic.lean",
        "theorem tendsto_of_tendsto_of_tendsto_of_le_of_le ",
        ["tendsto_of_tendsto_of_tendsto_of_le_of_le"],
        "declaration",
    ),
    "geometric_sum": (
        "Mathlib/Analysis/SpecificLimits/Normed.lean",
        "theorem hasSum_geometric_of_abs_lt_one",
        ["hasSum_geometric_of_abs_lt_one"],
        "declaration",
    ),
    "geometric_summable": (
        "Mathlib/Analysis/SpecificLimits/Normed.lean",
        "theorem summable_geometric_of_abs_lt_one",
        ["summable_geometric_of_abs_lt_one"],
        "declaration",
    ),
    "series_scale": (
        "Mathlib/Topology/Algebra/InfiniteSum/Ring.lean",
        "theorem HasSum.mul_left ",
        ["HasSum.mul_left"],
        "declaration",
    ),
    "series_add": (
        "Mathlib/Topology/Algebra/InfiniteSum/Basic.lean",
        "theorem HasProd.mul ",
        ["HasSum.add"],
        "to_additive-generated from HasProd.mul",
    ),
    "series_comparison": (
        "Mathlib/Analysis/Normed/Group/InfiniteSum.lean",
        "theorem Summable.of_norm_bounded ",
        ["Summable.of_norm_bounded"],
        "declaration",
    ),
    "determinant_product": (
        "Mathlib/LinearAlgebra/Matrix/Determinant/Basic.lean",
        "theorem det_mul (",
        ["Matrix.det_mul"],
        "declaration",
    ),
    "determinant_scale": (
        "Mathlib/LinearAlgebra/Matrix/Determinant/Basic.lean",
        "theorem det_smul (",
        ["Matrix.det_smul"],
        "declaration",
    ),
    "trace_cycle": (
        "Mathlib/LinearAlgebra/Matrix/Trace.lean",
        "theorem trace_mul_comm ",
        ["Matrix.trace_mul_comm"],
        "declaration",
    ),
    "rank_nullity": (
        "Mathlib/LinearAlgebra/FiniteDimensional/Lemmas.lean",
        "theorem finrank_range_add_finrank_ker ",
        ["LinearMap.finrank_range_add_finrank_ker"],
        "declaration",
    ),
    "transpose_product": (
        "Mathlib/Data/Matrix/Mul.lean",
        "theorem transpose_mul ",
        ["Matrix.transpose_mul"],
        "declaration",
    ),
    "sum_comparison": (
        "Mathlib/Algebra/Order/BigOperators/Group/Finset.lean",
        "@[to_additive (attr := gcongr) sum_le_sum]",
        ["Finset.sum_le_sum"],
        "explicit to_additive alias",
    ),
    "sum_nonnegative": (
        "Mathlib/Algebra/Order/BigOperators/Group/Finset.lean",
        "@[to_additive sum_nonneg]",
        ["Finset.sum_nonneg"],
        "explicit to_additive alias",
    ),
    "sum_scale": (
        "Mathlib/Algebra/BigOperators/Ring/Finset.lean",
        "lemma mul_sum ",
        ["Finset.mul_sum"],
        "declaration",
    ),
    "sum_subtract": (
        "Mathlib/Algebra/BigOperators/Group/Finset/Defs.lean",
        "theorem prod_div_distrib ",
        ["Finset.sum_sub_distrib"],
        "to_additive-generated from Finset.prod_div_distrib",
    ),
    "sum_absolute": (
        "Mathlib/Algebra/Order/BigOperators/Group/Finset.lean",
        "theorem abs_sum_le_sum_abs ",
        ["Finset.abs_sum_le_sum_abs"],
        "declaration",
    ),
    "continuous_divide": (
        "Mathlib/Topology/Algebra/GroupWithZero.lean",
        "theorem Continuous.div ",
        ["Continuous.div"],
        "declaration",
    ),
    "maximum": (
        "Mathlib/Topology/Order/Compact.lean",
        "theorem IsCompact.exists_isMaxOn ",
        ["IsCompact.exists_isMaxOn"],
        "declaration",
    ),
    "intermediate": (
        "Mathlib/Topology/Order/IntermediateValue.lean",
        "theorem intermediate_value_Icc ",
        ["intermediate_value_Icc"],
        "declaration",
    ),
    "monotone_limit": (
        "Mathlib/Topology/Order/MonotoneConvergence.lean",
        "theorem tendsto_atTop_ciSup ",
        ["tendsto_atTop_ciSup"],
        "declaration",
    ),
    "sum_addition": (
        "Mathlib/Algebra/BigOperators/Group/Finset/Basic.lean",
        "theorem prod_mul_distrib ",
        ["Finset.sum_add_distrib"],
        "to_additive-generated from Finset.prod_mul_distrib",
    ),
    "sum_congruence": (
        "Mathlib/Algebra/BigOperators/Group/Finset/Basic.lean",
        "theorem prod_congr ",
        ["Finset.sum_congr"],
        "to_additive-generated from Finset.prod_congr",
    ),
    "square_nonnegative": (
        "Mathlib/Algebra/Order/Ring/Unbundled/Basic.lean",
        "lemma sq_nonneg ",
        ["sq_nonneg"],
        "declaration",
    ),
    "product_nonnegative": (
        "Mathlib/Algebra/Order/GroupWithZero/Basic.lean",
        "alias mul_nonneg := Left.mul_nonneg",
        ["mul_nonneg"],
        "alias",
    ),
    "multiply_inequality": (
        "Mathlib/Algebra/Order/GroupWithZero/Basic.lean",
        "simpa only [mul_zero] using mul_le_mul_of_nonneg_left hb ha",
        ["mul_le_mul_of_nonneg_left"],
        "explicit upstream application; argument order inspected",
    ),
    "absolute_product": (
        "Mathlib/Algebra/Order/Ring/Abs.lean",
        "lemma abs_mul (",
        ["abs_mul"],
        "declaration",
    ),
    "absolute_nonnegative": (
        "Mathlib/Algebra/Order/Group/Abs.lean",
        "(abs_of_nonneg ha).symm",
        ["abs_of_nonneg"],
        "explicit upstream application",
    ),
    "real_norm": (
        "Mathlib/Analysis/Normed/Group/Real.lean",
        "theorem norm_eq_abs ",
        ["Real.norm_eq_abs"],
        "declaration",
    ),
    "compact_interval": (
        "Mathlib/Topology/Order/Compact.lean",
        "export CompactIccSpace (isCompact_Icc)",
        ["isCompact_Icc"],
        "exported compact-interval field",
    ),
    "constant_limit": (
        "Mathlib/Topology/Neighborhoods.lean",
        "theorem tendsto_const_nhds ",
        ["tendsto_const_nhds"],
        "declaration",
    ),
    "constant_continuous": (
        "Mathlib/Topology/Continuous.lean",
        "theorem continuous_const ",
        ["continuous_const"],
        "declaration",
    ),
    "division_inverse": (
        "Mathlib/Algebra/Group/Defs.lean",
        "theorem div_eq_mul_inv ",
        ["div_eq_mul_inv"],
        "declaration",
    ),
}

HELPER_KEYS = (
    "sum_addition", "sum_congruence", "square_nonnegative", "product_nonnegative",
    "multiply_inequality", "absolute_product", "absolute_nonnegative", "real_norm",
    "compact_interval", "constant_limit", "constant_continuous", "division_inverse",
)


def clean(proof: str) -> str:
    return textwrap.dedent(proof).strip()


def integral(body: str, a: str = "a", b: str = "b") -> str:
    return f"(intervalIntegral (fun x : Real => {body}) {a} {b} MeasureTheory.volume)"


def isum(n: int, body: str) -> str:
    return f"(Finset.univ : Finset (Fin {n})).sum (fun i => {body})"


def probability_preamble(n: int, x: bool = True) -> str:
    binders = f"(p {'X ' if x else ''}: Fin {n} -> Real)"
    return (
        f"forall {binders}, (forall i, 0 <= p i) -> "
        f"{isum(n, 'p i')} = 1 -> "
    )


def build_records() -> list[dict]:
    records: list[dict] = []

    def add(
        number: int,
        family: str,
        structural: str,
        variant: int,
        topic: str,
        title: str,
        statement: str,
        formal: str,
        proof: str,
        refs: list[str],
        rationale: str,
        reuse: str,
        parameters: dict,
    ) -> None:
        fid = f"medium-f{number:02d}-{family}"
        task_id = f"bench-{fid}-v{variant:02d}"
        records.append(
            {
                "id": task_id,
                "tier": "medium",
                "title": title,
                "statement": statement,
                "formal_statement": formal,
                "reference_proof": clean(proof),
                "imports": ["Mathlib"],
                "status": "candidate",
                "full_eligible": True,
                "source": {
                    "title": "Original undergraduate LEANBENCHMARK exercise; pinned primary Mathlib APIs",
                    "url": BLOB + API[refs[0]][0],
                    "license": "Original prose, proof wrapper, and generator: MIT. Mathlib: Apache-2.0.",
                    "original_license": "MIT",
                    "upstream_license": "Apache-2.0",
                    "attribution": (
                        "Original AI-authored exercise and reference wrapper for the user's benchmark. "
                        "No external exam or textbook exercise is copied. API authors retain their "
                        "upstream attribution; API reuse is not a claim of original mathematics."
                    ),
                    "kind": "original",
                    "api_reference_scope": (
                        "Explicit domain theorem applications and finite-sum proof infrastructure. "
                        "Tactic internals, typeclass search, and the ambient simp database are not "
                        "an exhaustively enumerated dependency graph."
                    ),
                    "_api_keys": refs,
                },
                "tags": [
                    "original",
                    "nonmath-major-undergraduate",
                    f"topic:{topic}",
                    f"family:{fid}",
                    f"structural-family:{structural}",
                    f"variant:{variant:02d}",
                    "parameterized-or-related-original",
                    "not-independent-diversity",
                    "split:group-by-structural-family",
                    "proof-regime:library-assisted",
                    "calibration:ai-scope-review-not-empirical",
                    "verification:pending-main-runner",
                    f"lean:v{LEAN}",
                    f"mathlib:{REV}",
                ],
                "readiness_notes": (
                    f"{rationale} Library reuse: {reuse} "
                    "MEDIUM is an AI review of mathematical scope for non-mathematics undergraduates, "
                    "not empirical solver difficulty and not a claim about Lean proof length. "
                    "full_eligible=true records this requested scope review only; status remains "
                    "candidate. No Lean elaboration, kernel acceptance, or axiom audit is claimed. "
                    "The main runner must check this exact statement and proof on the pinned toolchain. "
                    "Related variants and conservative structural groups must remain in one split."
                ),
                "origin": "original",
                "lean_project": "mathlib",
                "family": fid,
                "structural_family": structural,
                "variant": variant,
                "parameters": parameters,
                "difficulty_review": {
                    "reviewer": "AI (Codex)",
                    "review_type": "mathematical-scope-only",
                    "tier": "medium",
                    "audience": "undergraduate non-mathematics majors",
                    "decision": "eligible-subject-to-main-runner",
                    "rationale": rationale,
                    "empirically_calibrated": False,
                    "human_reviewed": False,
                    "lean_length_is_difficulty_proxy": False,
                    "library_reuse_disclosure": reuse,
                },
                "proof_metadata": {
                    "regime": "library-assisted",
                    "direct_main_result_retrieval": number not in (22, 23, 24, 25, 26),
                    "retrieval_disclosure": reuse,
                    "automation": (
                        "Ordinary kernel-producing Mathlib tactics only; the runner still must "
                        "elaborate the term and inspect its actual axiom dependencies."
                    ),
                },
                "verification": {
                    "status": "pending",
                    "lean_version": LEAN,
                    "mathlib_commit": REV,
                    "elaborated": False,
                    "kernel_checked": False,
                    "axiom_audit": "pending-main-runner",
                    "responsibility": "main benchmark runner",
                },
                "diversity": {
                    "family_variant_count": 3,
                    "corpus_records": 90,
                    "named_task_families": 30,
                    "conservative_structural_groups": 25,
                    "independent_task_count_claimed": False,
                    "split_group": f"medium-structure-{structural}",
                    "warning": (
                        "Parameter substitutions are related tasks, not independent discoveries. "
                        "Some named families are additionally merged into broader structural groups."
                    ),
                },
            }
        )

    for v, n in enumerate((2, 3, 4), 1):
        add(
            1, "exponential-chain", "chain-rule", v, "calculus",
            f"Derivative of exp(x^{n})",
            f"For every real x, prove that t -> exp(t^{n}) has derivative "
            f"exp(x^{n}) * ({n} * x^{n - 1}) at x.",
            f"forall x : Real, HasDerivAt (fun t : Real => Real.exp (t^{n})) "
            f"(Real.exp (x^{n}) * ({n} * x^{n - 1})) x",
            f"""
            by
              intro x
              simpa using (Real.hasDerivAt_exp (x^{n})).comp x (hasDerivAt_pow {n} x)
            """,
            ["chain", "exp_derivative", "power_derivative"],
            "Combines a nonlinear inner derivative with the exponential chain rule.",
            "Direct chain-rule and elementary-derivative retrieval; not differentiation from limits.",
            {"degree": n},
        )
        add(
            2, "polynomial-exponential-product", "product-rule", v, "calculus",
            f"Derivative of x^{n} exp(x)",
            f"For every real x, prove that t -> t^{n} exp(t) has derivative "
            f"({n} * x^{n - 1}) exp(x) + x^{n} exp(x) at x.",
            f"forall x : Real, HasDerivAt (fun t : Real => t^{n} * Real.exp t) "
            f"(({n} * x^{n - 1}) * Real.exp x + x^{n} * Real.exp x) x",
            f"""
            by
              intro x
              simpa using (hasDerivAt_pow {n} x).mul (Real.hasDerivAt_exp x)
            """,
            ["product", "power_derivative", "exp_derivative"],
            "Uses the product rule with two nonconstant differentiable factors.",
            "Direct product-rule retrieval with elementary derivatives; no limit-based reconstruction.",
            {"degree": n},
        )
        add(
            3, "polynomial-quotient", "quotient-rule", v, "calculus",
            f"Derivative of x^{n}/g(x) at a nonzero denominator",
            f"For every real function g and reals x,d, if g has derivative d at x and g(x) is "
            f"nonzero, prove that t -> t^{n}/g(t) has derivative "
            f"(({n} * x^{n - 1}) g(x) - x^{n} d)/g(x)^2 at x.",
            f"forall (g : Real -> Real) (x d : Real), HasDerivAt g d x -> g x \u2260 0 -> "
            f"HasDerivAt (fun t : Real => t^{n} / g t) "
            f"((({n} * x^{n - 1}) * g x - x^{n} * d) / (g x)^2) x",
            f"""
            by
              intro g x d hg hne
              simpa using (hasDerivAt_pow {n} x).div hg hne
            """,
            ["quotient", "power_derivative"],
            "Applies the quotient rule while retaining its essential nonzero-denominator hypothesis.",
            "Direct quotient-rule retrieval; the arbitrary denominator is specified by a derivative hypothesis.",
            {"numerator_degree": n},
        )
        add(
            4, "logarithm-positive-quadratic", "chain-rule", v, "calculus",
            f"Derivative of log(x^2+{n})",
            f"For every real x, prove that t -> log(t^2+{n}) has derivative "
            f"(2*x)/(x^2+{n}) at x. The denominator is positive for every real x.",
            f"forall x : Real, HasDerivAt (fun t : Real => Real.log (t^2 + {n})) "
            f"((2*x)/(x^2 + {n})) x",
            f"""
            by
              intro x
              have h : HasDerivAt (fun t : Real => t^2 + {n}) (2*x) x := by
                simpa using (hasDerivAt_pow 2 x).add_const ({n} : Real)
              apply h.log
              intro hzero
              nlinarith [sq_nonneg x]
            """,
            ["log_derivative", "power_derivative", "add_constant"],
            "Differentiates a logarithmic composite and proves the argument cannot vanish.",
            "Direct logarithmic derivative retrieval plus a nonnegative-square argument; merged with chain-rule tasks.",
            {"positive_shift": n},
        )

    for v, n in enumerate((2, 3, 4), 1):
        add(
            5, "monomial-integral", "antiderivative-evaluation", v, "integration",
            f"Oriented integral of x^{n}",
            f"For all real endpoints a,b, with no ordering assumption, prove that the oriented "
            f"Lebesgue interval integral of x^{n} from a to b is "
            f"(b^{n + 1}-a^{n + 1})/{n + 1}.",
            f"forall a b : Real, {integral(f'x^{n}')} = (b^{n + 1}-a^{n + 1})/{n + 1}",
            f"""
            by
              intro a b
              convert (intervalIntegral.integral_pow (a := a) (b := b) {n}) using 1 <;> norm_num
            """,
            ["integral_power"],
            "Evaluates a definite integral by the power antiderivative, including reversed endpoints.",
            "Direct integral theorem retrieval; mathematical calculus scope, not from-scratch measure integration.",
            {"degree": n},
        )
    for v, (fn, value, prose) in enumerate(
        (
            ("exp", "Real.exp b - Real.exp a", "exp(b)-exp(a)"),
            ("sin", "Real.cos a - Real.cos b", "cos(a)-cos(b)"),
            ("cos", "Real.sin b - Real.sin a", "sin(b)-sin(a)"),
        ), 1
    ):
        add(
            6, "elementary-integral", "antiderivative-evaluation", v, "integration",
            f"Oriented integral of {fn}",
            f"For all real endpoints a,b, with no ordering assumption, prove that the oriented "
            f"Lebesgue interval integral of {fn}(x) from a to b equals {prose}.",
            f"forall a b : Real, {integral(f'Real.{fn} x')} = {value}",
            f"""
            by
              intro a b
              exact intervalIntegral.integral_{fn}
            """,
            [f"integral_{fn}"],
            "Uses the elementary exponential or trigonometric antiderivative and endpoint subtraction.",
            "Direct library retrieval, explicitly merged with monomial antiderivative evaluation for diversity.",
            {"integrand": fn},
        )
    for v, c in enumerate((-1, 0, 2), 1):
        mid = f"({c} : Real)"
        add(
            7, "integral-concatenation", "interval-additivity", v, "integration",
            f"Concatenating integrals through {c}",
            f"For every continuous real function f and all real a,b, prove that its oriented "
            f"Lebesgue integral from a to {c} plus that from {c} to b equals that from a to b. "
            "No ordering of these three points is assumed.",
            "forall (f : Real -> Real) (a b : Real), Continuous f -> "
            f"{integral('f x', 'a', mid)} + {integral('f x', mid, 'b')} = {integral('f x')}",
            f"""
            by
              intro f a b hf
              exact intervalIntegral.integral_add_adjacent_intervals
                (hf.intervalIntegrable a {mid}) (hf.intervalIntegrable {mid} b)
            """,
            ["integral_adjacent", "continuous_integrable"],
            "Proves interval additivity using integrability supplied by continuity, even for reversed pieces.",
            "Retrieves additivity after discharging both analytic integrability requirements.",
            {"junction": c},
        )
    for v, cap in enumerate((1, 2, 4), 1):
        add(
            8, "integral-upper-bound", "integral-order-comparison", v, "integration",
            f"Bounding an integral by {cap} times interval length",
            f"For every real function f and real a,b with a<=b, assume f is continuous on the "
            f"whole real line and f(x)<={cap} for every x in [a,b]. Prove that its Lebesgue "
            f"interval integral from a to b is at most (b-a)*{cap}. No lower bound on f is assumed.",
            "forall (f : Real -> Real) (a b : Real), a <= b -> Continuous f -> "
            f"(forall x : Real, x \u2208 Set.Icc a b -> f x <= {cap}) -> "
            f"{integral('f x')} <= (b-a)*{cap}",
            f"""
            by
              intro f a b hab hf hbound
              have h := intervalIntegral.integral_mono_on (\u03bc := MeasureTheory.volume) hab
                (hf.intervalIntegrable a b)
                ((continuous_const : Continuous (fun _ : Real => ({cap} : Real))).intervalIntegrable a b)
                hbound
              simpa using h
            """,
            ["integral_mono", "continuous_integrable", "integral_const"],
            "Transfers a pointwise bound to an integral using interval order and continuity.",
            "Direct monotonicity and constant-integral retrieval, with all sign and domain hypotheses stated.",
            {"upper_bound": cap},
        )
    for v, (c, d) in enumerate(((2, 3), (-1, 4), (3, -2)), 1):
        add(
            9, "integral-linearity", "integral-linearity", v, "integration",
            f"Integral of {c}f+{d}g",
            f"For all continuous real functions f,g and all real endpoints a,b, prove that the "
            f"oriented Lebesgue integral of {c}*f(x)+({d})*g(x) from a to b is {c} times the "
            f"integral of f plus ({d}) times the integral of g over the same endpoints.",
            "forall (f g : Real -> Real) (a b : Real), Continuous f -> Continuous g -> "
            f"{integral(f'({c}) * f x + ({d}) * g x')} = "
            f"({c}) * {integral('f x')} + ({d}) * {integral('g x')}",
            f"""
            by
              intro f g a b hf hg
              have hcf : Continuous (fun x : Real => ({c}) * f x) := by fun_prop
              have hdg : Continuous (fun x : Real => ({d}) * g x) := by fun_prop
              rw [intervalIntegral.integral_add (hcf.intervalIntegrable a b) (hdg.intervalIntegrable a b)]
              rw [intervalIntegral.integral_const_mul, intervalIntegral.integral_const_mul]
            """,
            ["integral_add", "integral_scale", "continuous_integrable"],
            "Establishes linearity for two integrable nonconstant functions, including negative coefficients.",
            "Combines addition and scalar-linearity APIs; continuity automation supplies integrability.",
            {"first_coefficient": c, "second_coefficient": d},
        )

    for v, n in enumerate((2, 3, 4), 1):
        add(
            10, "sequence-limit-algebra", "limit-algebra", v, "limits",
            f"Limit of u(n)^{n}+v(n)",
            f"For all real sequences u,v and real numbers a,b, if u tends to a and v tends to b "
            f"as the natural index tends to infinity, prove that u(k)^{n}+v(k) tends to a^{n}+b.",
            "forall (u v : Nat -> Real) (a b : Real), "
            "Filter.Tendsto u Filter.atTop (nhds a) -> "
            "Filter.Tendsto v Filter.atTop (nhds b) -> "
            f"Filter.Tendsto (fun k : Nat => (u k)^{n} + v k) Filter.atTop (nhds (a^{n}+b))",
            f"""
            by
              intro u v a b hu hv
              exact (hu.pow {n}).add hv
            """,
            ["limit_power", "limit_add"],
            "Combines the power and addition laws for limits of arbitrary convergent sequences.",
            "Direct limit-algebra retrieval; no epsilon-delta reconstruction is claimed.",
            {"power": n},
        )
    for v, (num, den) in enumerate(((1, 2), (2, 3), (-1, 3)), 1):
        ratio = f"(({num} : Real) / {den})"
        add(
            11, "geometric-decay", "geometric-decay", v, "limits",
            f"Geometric decay with ratio {num}/{den}",
            f"Prove that the real sequence ({num}/{den})^n tends to zero as n tends to infinity.",
            f"Filter.Tendsto (fun n : Nat => {ratio}^n) Filter.atTop (nhds (0 : Real))",
            """
            by
              apply tendsto_pow_atTop_nhds_zero_of_abs_lt_one
              norm_num
            """,
            ["geometric_limit"],
            "Proves convergence of a geometric sequence by checking its ratio lies in absolute value below one.",
            "Direct geometric-limit retrieval with exact rational arithmetic; includes an alternating sequence.",
            {"numerator": num, "denominator": den},
        )
    for v, den in enumerate((2, 3, 5), 1):
        ratio = f"((1 : Real) / {den})"
        add(
            12, "squeezed-sequence", "squeeze-theorem", v, "limits",
            f"A sequence squeezed below (1/{den})^n",
            f"For every real sequence u with 0<=u(n)<=(1/{den})^n for every natural n, "
            "prove that u tends to zero.",
            "forall u : Nat -> Real, (forall n : Nat, 0 <= u n) -> "
            f"(forall n : Nat, u n <= {ratio}^n) -> "
            "Filter.Tendsto u Filter.atTop (nhds (0 : Real))",
            f"""
            by
              intro u hnonneg hbound
              have hg : Filter.Tendsto (fun n : Nat => {ratio}^n) Filter.atTop (nhds (0 : Real)) :=
                tendsto_pow_atTop_nhds_zero_of_abs_lt_one (by norm_num)
              exact tendsto_of_tendsto_of_tendsto_of_le_of_le tendsto_const_nhds hg hnonneg hbound
            """,
            ["squeeze", "geometric_limit"],
            "Uses the squeeze theorem to establish convergence of an otherwise unspecified sequence.",
            "Combines a geometric limit with the general squeeze API; this is not an explicit-sequence rewrite.",
            {"geometric_denominator": den},
        )
    for v, c in enumerate((2, -3, 5), 1):
        add(
            13, "scaled-geometric-series", "geometric-series", v, "series",
            f"Sum of the series {c}r^n",
            f"For every real r with |r|<1, prove that the infinite real series whose nth term "
            f"is ({c})*r^n, starting at n=0, converges with sum ({c})/(1-r).",
            f"forall r : Real, abs r < 1 -> HasSum (fun n : Nat => ({c}) * r^n) (({c})/(1-r))",
            f"""
            by
              intro r hr
              simpa [div_eq_mul_inv] using (hasSum_geometric_of_abs_lt_one hr).mul_left ({c} : Real)
            """,
            ["geometric_sum", "series_scale"],
            "Establishes convergence and the exact sum of a parameterized infinite series, including negative ratios.",
            "Direct geometric-series and scalar-series retrieval, with no independent discovery claim for variants.",
            {"coefficient": c},
        )
        add(
            14, "sum-of-geometric-series", "geometric-series", v, "series",
            f"Adding the series {c}r^n and s^n",
            f"For all real r,s with |r|<1 and |s|<1, prove that the infinite series with nth term "
            f"({c})*r^n+s^n, starting at n=0, has sum ({c})/(1-r)+1/(1-s).",
            f"forall r s : Real, abs r < 1 -> abs s < 1 -> "
            f"HasSum (fun n : Nat => ({c})*r^n+s^n) (({c})/(1-r)+1/(1-s))",
            f"""
            by
              intro r s hr hs
              simpa [div_eq_mul_inv] using
                ((hasSum_geometric_of_abs_lt_one hr).mul_left ({c} : Real)).add
                  (hasSum_geometric_of_abs_lt_one hs)
            """,
            ["geometric_sum", "series_scale", "series_add"],
            "Combines two convergent infinite series and tracks both limits; the ratios are independent parameters.",
            "Retrieves geometric sums and the sum rule; conservatively grouped with scaled geometric series.",
            {"first_coefficient": c},
        )
    for v, den in enumerate((2, 3, 4), 1):
        add(
            15, "absolute-series-comparison", "series-comparison", v, "series",
            f"Absolute geometric domination with denominator {den}",
            f"For every real sequence u satisfying |u(n)|<=(1/{den})^n for all natural n, "
            "prove that the series of u(n), starting at zero, is summable.",
            "forall u : Nat -> Real, "
            f"(forall n : Nat, abs (u n) <= ((1 : Real)/{den})^n) -> Summable u",
            f"""
            by
              intro u hbound
              have hg : Summable (fun n : Nat => ((1 : Real)/{den})^n) :=
                summable_geometric_of_abs_lt_one (by norm_num)
              apply hg.of_norm_bounded
              intro n
              simpa only [Real.norm_eq_abs] using hbound n
            """,
            ["series_comparison", "geometric_summable"],
            "Applies the absolute comparison test to a completely unspecified real series.",
            "Direct comparison-test and geometric summability retrieval; the target is Summable, not a claimed exact sum.",
            {"denominator": den},
        )

    for v, n in enumerate((2, 3, 4), 1):
        add(
            16, "determinant-three-factors", "determinant-multiplicativity", v, "linear-algebra",
            f"Determinant of a product of three {n} by {n} matrices",
            f"For every three real {n} by {n} matrices A,B,C, prove det((AB)C)=det(A)det(B)det(C).",
            f"forall A B C : Matrix (Fin {n}) (Fin {n}) Real, "
            "Matrix.det (A*B*C) = Matrix.det A * Matrix.det B * Matrix.det C",
            """
            by
              intro A B C
              rw [Matrix.det_mul, Matrix.det_mul]
            """,
            ["determinant_product"],
            "Applies the central determinant multiplicativity theorem to a multi-factor matrix product.",
            "Two direct applications of determinant multiplicativity, not a permutation expansion proof.",
            {"dimension": n},
        )
        add(
            17, "rectangular-trace-cycle", "trace-cyclicity", v, "linear-algebra",
            f"Trace cyclicity for {n} by {n + 1} and {n + 1} by {n} matrices",
            f"For every real {n} by {n + 1} matrix A and real {n + 1} by {n} matrix B, "
            "prove trace(AB)=trace(BA), although the two square products have different sizes.",
            f"forall (A : Matrix (Fin {n}) (Fin {n + 1}) Real) "
            f"(B : Matrix (Fin {n + 1}) (Fin {n}) Real), "
            "Matrix.trace (A*B) = Matrix.trace (B*A)",
            """
            by
              intro A B
              exact Matrix.trace_mul_comm A B
            """,
            ["trace_cycle"],
            "Uses cyclicity of trace for rectangular factors, rather than incorrectly asserting AB=BA.",
            "Direct trace theorem retrieval; the finite double-sum argument is encapsulated by Mathlib.",
            {"rows": n, "columns": n + 1},
        )
        add(
            18, "rank-nullity", "rank-nullity", v, "linear-algebra",
            f"Rank-nullity for a map from R^{n + 2} to R^{n}",
            f"For every real linear map f from R^{n + 2} to R^{n}, prove that the real dimension "
            f"of its image plus the real dimension of its kernel is {n + 2}.",
            f"forall f : (Fin {n + 2} -> Real) \u2192\u2097[Real] (Fin {n} -> Real), "
            f"Module.finrank Real f.range + Module.finrank Real f.ker = {n + 2}",
            """
            by
              intro f
              simpa using f.finrank_range_add_finrank_ker
            """,
            ["rank_nullity"],
            "States the full rank-nullity relation for arbitrary finite-dimensional real linear maps.",
            "Direct rank-nullity retrieval and coordinate-space dimension simplification; not a basis-construction proof.",
            {"domain_dimension": n + 2, "codomain_dimension": n},
        )
        add(
            19, "transpose-product", "transpose-and-gram", v, "linear-algebra",
            f"Transpose of a rectangular product with inner dimension {n + 1}",
            f"For every real {n} by {n + 1} matrix A and real {n + 1} by {n + 2} matrix B, "
            "prove that the transpose of AB is transpose(B) times transpose(A).",
            f"forall (A : Matrix (Fin {n}) (Fin {n + 1}) Real) "
            f"(B : Matrix (Fin {n + 1}) (Fin {n + 2}) Real), "
            "(A*B).transpose = B.transpose * A.transpose",
            """
            by
              intro A B
              exact Matrix.transpose_mul A B
            """,
            ["transpose_product"],
            "Handles dimension compatibility and reversal of matrix multiplication under transpose.",
            "Direct transpose-product retrieval; merged with Gram symmetry rather than counted as independent structure.",
            {"rows": n, "inner": n + 1, "columns": n + 2},
        )
        add(
            20, "determinant-scaling", "determinant-homogeneity", v, "linear-algebra",
            f"Degree-{n} homogeneity of the determinant",
            f"For every real scalar c and real {n} by {n} matrix A, prove det(cA)=c^{n}det(A). "
            "The scalar may be zero or negative; cA means entrywise scalar multiplication.",
            f"forall (c : Real) (A : Matrix (Fin {n}) (Fin {n}) Real), "
            f"Matrix.det (c \u2022 A) = c^{n} * Matrix.det A",
            """
            by
              intro c A
              simpa using Matrix.det_smul A c
            """,
            ["determinant_scale"],
            "Uses the degree-n homogeneity of a determinant and distinguishes scalar from matrix multiplication.",
            "Direct determinant-scaling retrieval; a multilinear proof is not reconstructed.",
            {"dimension": n},
        )
        add(
            21, "gram-symmetry", "transpose-and-gram", v, "linear-algebra",
            f"Symmetry of the Gram matrix for {n + 1} by {n} data",
            f"For every real {n + 1} by {n} matrix A, prove that the Gram matrix "
            "transpose(A) A is symmetric, meaning its transpose equals itself.",
            f"forall A : Matrix (Fin {n + 1}) (Fin {n}) Real, "
            "(A.transpose * A).transpose = A.transpose * A",
            """
            by
              intro A
              exact Matrix.transpose_mul A.transpose A
            """,
            ["transpose_product"],
            "Derives the structural symmetry of a Gram matrix used in least-squares linear algebra.",
            "Transpose-product retrieval plus definitional double transpose; no positive-definiteness claim is made.",
            {"rows": n + 1, "columns": n},
        )

    for v, n in enumerate((3, 5, 8), 1):
        expectation = isum(n, "p i * X i")
        event = isum(n, "if t <= X i then p i else 0")
        second = isum(n, "p i * (X i)^2")
        central = isum(n, "p i * (X i - m)^2")
        tail = isum(n, "if t^2 <= (X i-m)^2 then p i else 0")
        population = (
            f"On the sample space {{0,...,{n - 1}}}, let p be arbitrary real weights with "
            "p(i)>=0 for every outcome and sum_i p(i)=1. "
        )
        add(
            22, "finite-markov", "moment-tail-bounds", v, "probability",
            f"Markov's inequality on {n} weighted outcomes",
            population
            + "For every nonnegative real random variable X and every real t>0, prove "
            "t*P(X>=t)<=E[X], where P(X>=t)=sum_i (p(i) if t<=X(i), else 0) "
            "and E[X]=sum_i p(i)X(i).",
            probability_preamble(n)
            + "(forall i, 0 <= X i) -> forall t : Real, 0 < t -> "
            + f"t * ({event}) <= {expectation}",
            """
            by
              classical
              intro p X hp htotal hX t ht
              rw [Finset.mul_sum]
              apply Finset.sum_le_sum
              intro i hi
              by_cases h : t <= X i
              \u00b7 simp only [if_pos h]
                simpa [mul_comm] using mul_le_mul_of_nonneg_left h (hp i)
              \u00b7 simp only [if_neg h, mul_zero]
                exact mul_nonneg (hp i) (hX i)
            """,
            ["sum_comparison", "sum_scale"],
            "Constructs a finite probability tail bound by comparing weighted contributions outcome by outcome.",
            "No Markov theorem retrieval; uses finite-sum monotonicity and elementary nonnegative multiplication.",
            {"outcomes": n},
        )
        add(
            23, "finite-chebyshev", "moment-tail-bounds", v, "probability",
            f"Chebyshev's inequality on {n} weighted outcomes",
            population
            + "For every real random variable X and real m,t such that sum_i p(i)X(i)=m "
            "and t>0, prove t^2*P((X-m)^2>=t^2)<=sum_i p(i)(X(i)-m)^2. "
            "The event probability is the sum of p(i) over exactly the outcomes satisfying "
            "t^2<=(X(i)-m)^2. No sign condition on X is assumed.",
            probability_preamble(n)
            + f"forall m t : Real, {expectation} = m -> 0 < t -> t^2 * ({tail}) <= {central}",
            """
            by
              classical
              intro p X hp htotal m t hmean ht
              rw [Finset.mul_sum]
              apply Finset.sum_le_sum
              intro i hi
              by_cases h : t^2 <= (X i-m)^2
              \u00b7 simp only [if_pos h]
                simpa [mul_comm] using mul_le_mul_of_nonneg_left h (hp i)
              \u00b7 simp only [if_neg h, mul_zero]
                exact mul_nonneg (hp i) (sq_nonneg (X i-m))
            """,
            ["sum_comparison", "sum_scale"],
            "Models the mean and variance explicitly and establishes the second-moment probability tail bound.",
            "No Chebyshev theorem retrieval; the shared moment-bound argument is grouped with Markov for diversity.",
            {"outcomes": n},
        )
        add(
            24, "variance-decomposition", "variance-and-second-moment", v, "probability",
            f"Variance identity and second-moment bound on {n} outcomes",
            population
            + "For every real random variable X and real m with sum_i p(i)X(i)=m, prove both "
            "sum_i p(i)(X(i)-m)^2=sum_i p(i)X(i)^2-m^2 and "
            "m^2<=sum_i p(i)X(i)^2.",
            probability_preamble(n)
            + f"forall m : Real, {expectation} = m -> "
            + f"({central} = {second} - m^2) \u2227 (m^2 <= {second})",
            f"""
            by
              intro p X hp htotal m hmean
              have he : {central} = {second} - m^2 := by
                calc
                  {central} =
                      {isum(n, 'p i * (X i)^2 - (2*m)*(p i*X i) + m^2*p i')} := by
                    apply Finset.sum_congr rfl
                    intro i hi
                    ring
                  _ = {second} - m^2 := by
                    rw [Finset.sum_add_distrib, Finset.sum_sub_distrib,
                      \u2190 Finset.mul_sum, \u2190 Finset.mul_sum, hmean, htotal]
                    ring
              have hn : 0 <= {central} :=
                Finset.sum_nonneg (fun i hi => mul_nonneg (hp i) (sq_nonneg (X i-m)))
              constructor
              \u00b7 exact he
              \u00b7 rw [he] at hn
                linarith
            """,
            ["sum_nonnegative", "sum_scale", "sum_subtract"],
            "Derives a variance decomposition using normalization and the mean, then proves the second-moment inequality.",
            "Finite-sum distribution and nonnegative-square reasoning, not a retrieved variance identity.",
            {"outcomes": n},
        )
        ps = isum(n, "if i \u2208 s then p i else 0")
        pt = isum(n, "if i \u2208 t then p i else 0")
        pu = isum(n, "if i \u2208 s \u222a t then p i else 0")
        add(
            25, "finite-union-bound", "event-union-bound", v, "probability",
            f"The union bound on {n} weighted outcomes",
            population
            + "For all events s,t (subsets of this finite sample space), prove P(s union t)<=P(s)+P(t), "
            "where P(A)=sum_i (p(i) if i belongs to A, else 0). Disjointness is not assumed.",
            probability_preamble(n, x=False)
            + f"forall s t : Finset (Fin {n}), {pu} <= ({ps}) + ({pt})",
            """
            by
              classical
              intro p hp htotal s t
              rw [\u2190 Finset.sum_add_distrib]
              apply Finset.sum_le_sum
              intro i hi
              by_cases hs : i \u2208 s <;> by_cases ht : i \u2208 t <;>
                simp [hs, ht] <;> linarith [hp i]
            """,
            ["sum_comparison"],
            "Proves a probability inequality by distinguishing overlap and non-overlap outcomes of two arbitrary events.",
            "No measure-theoretic union-bound retrieval; pointwise event indicators and finite-sum monotonicity are used.",
            {"outcomes": n},
        )
        add(
            26, "absolute-expectation", "expectation-triangle-inequality", v, "probability",
            f"Absolute mean bounded by mean absolute value on {n} outcomes",
            population
            + "For every real random variable X, prove |sum_i p(i)X(i)|<=sum_i p(i)|X(i)|.",
            probability_preamble(n)
            + f"abs ({expectation}) <= {isum(n, 'p i * abs (X i)')}",
            f"""
            by
              intro p X hp htotal
              calc
                abs ({expectation}) <= {isum(n, 'abs (p i * X i)')} :=
                  Finset.abs_sum_le_sum_abs _ _
                _ = {isum(n, 'p i * abs (X i)')} := by
                  apply Finset.sum_congr rfl
                  intro i hi
                  rw [abs_mul, abs_of_nonneg (hp i)]
            """,
            ["sum_absolute"],
            "Relates the expectation of a signed random variable to its absolute first moment.",
            "Retrieves the finite triangle inequality, then uses nonnegative weights; not a measure-theory shortcut.",
            {"outcomes": n},
        )

    for v, n in enumerate((1, 2, 3), 1):
        add(
            27, "continuous-rational-function", "continuity-nonvanishing-denominator", v, "basic-analysis",
            f"Continuity of 1/((x^{n})^2+a) for positive a",
            f"For every positive real a, prove continuity on the whole real line of "
            f"x -> 1/((x^{n})^2+a).",
            f"forall a : Real, 0 < a -> Continuous (fun x : Real => 1/((x^{n})^2+a))",
            f"""
            by
              intro a ha
              have hd : Continuous (fun x : Real => (x^{n})^2+a) := by fun_prop
              apply (continuous_const : Continuous (fun _ : Real => (1 : Real))).div hd
              intro x hx
              nlinarith [sq_nonneg (x^{n})]
            """,
            ["continuous_divide"],
            "Combines continuity closure rules with a global proof that the denominator never vanishes.",
            "Retrieves continuity of division after proving its nonzero condition; polynomial continuity uses fun_prop.",
            {"inner_power": n},
        )
        lo = f"(-({n} : Real))"
        hi = f"({n} : Real)"
        interval = f"Set.Icc {lo} {hi}"
        add(
            28, "interval-maximum", "extreme-value-theorem", v, "basic-analysis",
            f"A continuous function attains its maximum on [-{n},{n}]",
            f"For every continuous real function f, prove there is a real x in [-{n},{n}] "
            f"such that f(y)<=f(x) for every real y in [-{n},{n}].",
            "forall f : Real -> Real, Continuous f -> exists x : Real, "
            f"x \u2208 {interval} \u2227 (forall y : Real, y \u2208 {interval} -> f y <= f x)",
            f"""
            by
              intro f hf
              obtain \u27e8x, hx, hmax\u27e9 :=
                (isCompact_Icc : IsCompact ({interval})).exists_isMaxOn
                  \u27e80, by constructor <;> norm_num\u27e9 hf.continuousOn
              exact \u27e8x, hx, fun y hy => hmax hy\u27e9
            """,
            ["maximum"],
            "Applies the extreme value theorem with a nonempty compact real interval and returns an attaining point.",
            "Direct compact-extremum retrieval, specialized to a first-year calculus interval; no compactness proof reconstructed.",
            {"radius": n},
        )
        add(
            29, "sign-change-root", "intermediate-value-theorem", v, "basic-analysis",
            f"A sign change forces a root in [-{n},{n}]",
            f"For every continuous real function f with f(-{n})<=0 and 0<=f({n}), prove "
            f"there exists a real x in the closed interval [-{n},{n}] with f(x)=0. "
            "The root is allowed to be an endpoint.",
            "forall f : Real -> Real, Continuous f -> "
            f"f {lo} <= 0 -> 0 <= f {hi} -> "
            f"exists x : Real, x \u2208 {interval} \u2227 f x = 0",
            f"""
            by
              intro f hf hleft hright
              exact intermediate_value_Icc (by norm_num : {lo} <= {hi})
                hf.continuousOn \u27e8hleft, hright\u27e9
            """,
            ["intermediate"],
            "Uses the intermediate value theorem to obtain an existential root with the correct closed-interval endpoints.",
            "Direct intermediate-value retrieval with sign hypotheses; endpoint equality is deliberately included.",
            {"radius": n},
        )
        cap = n + 1
        add(
            30, "bounded-monotone-convergence", "monotone-convergence", v, "basic-analysis",
            f"Convergence of a nondecreasing sequence bounded by {cap}",
            f"For every nondecreasing real sequence u with u(n)<={cap} for every natural n, "
            "prove there exists a real L such that u tends to L as n tends to infinity. "
            "No nonnegativity assumption is imposed.",
            "forall u : Nat -> Real, Monotone u -> "
            f"(forall n : Nat, u n <= {cap}) -> "
            "exists L : Real, Filter.Tendsto u Filter.atTop (nhds L)",
            f"""
            by
              intro u hmono hbound
              refine \u27e8iSup u, ?_\u27e9
              apply tendsto_atTop_ciSup hmono
              refine \u27e8({cap} : Real), ?_\u27e9
              rintro y \u27e8n, rfl\u27e9
              exact hbound n
            """,
            ["monotone_limit"],
            "Uses completeness of the real numbers through the bounded monotone sequence theorem.",
            "Direct monotone convergence to the supremum, after constructing the bounded-range hypothesis.",
            {"upper_bound": cap},
        )
    return sorted(records, key=lambda r: r["id"])


def fetch(path: str) -> tuple[str, bytes]:
    last: Exception | None = None
    for attempt in range(4):
        try:
            request = Request(RAW + path, headers={"User-Agent": "LEANBENCHMARK-medium-source-audit"})
            with urlopen(request, timeout=45) as response:
                return path, response.read()
        except Exception as exc:
            last = exc
            time.sleep(attempt + 1)
    raise RuntimeError(f"Could not inspect pinned primary source {path}") from last


def attach_source_audit(records: list[dict]) -> None:
    for record in records:
        keys = record["source"]["_api_keys"]
        for key in HELPER_KEYS:
            if any(symbol in record["reference_proof"] for symbol in API[key][2]) and key not in keys:
                keys.append(key)
    keys = sorted({key for r in records for key in r["source"]["_api_keys"]})
    paths = sorted({API[key][0] for key in keys} | {"lean-toolchain"})
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources = dict(pool.map(fetch, paths))
    observed = sources["lean-toolchain"].decode("utf-8").strip()
    if observed != f"leanprover/lean4:v{LEAN}":
        raise ValueError(f"Pinned primary toolchain mismatch: {observed}")
    checked_at = datetime.now(timezone.utc).isoformat()
    references = {}
    for key in keys:
        path, anchor, symbols, kind = API[key]
        lines = sources[path].decode("utf-8").splitlines()
        found = [i + 1 for i, line in enumerate(lines) if anchor in line]
        if not found:
            raise ValueError(f"Missing pinned API anchor {key}: {path}: {anchor}")
        line = found[0]
        references[key] = {
            "symbols": symbols,
            "path": path,
            "url": BLOB + path + f"#L{line}",
            "raw_url": RAW + path,
            "commit": REV,
            "source_sha256": hashlib.sha256(sources[path]).hexdigest(),
            "source_line": line,
            "source_anchor": anchor,
            "anchor_kind": kind,
            "primary_source_inspected": True,
            "checked_at": checked_at,
            "verification_scope": (
                "Pinned primary-source anchor fetched and matched; signature/source inspected by AI. "
                "Not a Lean compilation or transitive axiom audit."
            ),
        }
    for record in records:
        source = record["source"]
        source["api_references"] = [references[key] for key in source.pop("_api_keys")]
        source["accessed_at"] = checked_at[:10]
        source["toolchain_reference"] = {
            "url": BLOB + "lean-toolchain",
            "observed_content": observed,
            "source_sha256": hashlib.sha256(sources["lean-toolchain"]).hexdigest(),
            "checked_at": checked_at,
        }
        record["difficulty_review"]["reviewed_at"] = checked_at


def validate(records: list[dict]) -> dict:
    assert len(records) == 90
    ids = [r["id"] for r in records]
    assert len(set(ids)) == len(ids)
    assert len({r["formal_statement"] for r in records}) == 90
    families = Counter(r["family"] for r in records)
    structures = Counter(r["structural_family"] for r in records)
    assert len(families) == 30 and set(families.values()) == {3}
    assert len(structures) == 25
    other_formals = {}
    for path in OUT.glob("*.json"):
        if path.name.startswith("bench-"):
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("formal_statement"):
            other_formals[raw["formal_statement"]] = raw["id"]
    for record in records:
        Task.model_validate(record)
        validate_fragment(record["formal_statement"])
        validate_fragment(record["reference_proof"], proof=True)
        assert record["formal_statement"] not in other_formals, record["id"]
        assert record["imports"] == ["Mathlib"]
        assert record["status"] == "candidate" and record["full_eligible"] is True
        assert record["reference_proof"].startswith("by\n")
        assert record["source"]["api_references"]
        assert record["verification"]["kernel_checked"] is False
        assert not record["difficulty_review"]["empirically_calibrated"]
    return {
        "records": len(records),
        "task_families": len(families),
        "structural_groups": len(structures),
        "topics": dict(sorted(Counter(
            next(t.removeprefix("topic:") for t in r["tags"] if t.startswith("topic:"))
            for r in records
        ).items())),
        "schema_and_fragment_policy": "passed",
        "pinned_primary_source_presence_audit": "passed",
        "lean_compilation": "not-run; pending-main-runner",
        "axiom_audit": "not-run; pending-main-runner",
        "independent_task_count_claimed": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Audit generation without writing records.")
    args = parser.parse_args()
    records = build_records()
    attach_source_audit(records)
    summary = validate(records)
    if not args.check:
        assert OUT.is_dir(), "The existing medium corpus directory must exist."
        for record in records:
            path = OUT / (record["id"] + ".json")
            assert path.parent.resolve() == OUT.resolve()
            assert re.fullmatch(r"bench-[A-Za-z0-9_.-]+\.json", path.name)
            path.write_text(json.dumps(record, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
        readback = [
            json.loads((OUT / (record["id"] + ".json")).read_text(encoding="ascii"))
            for record in records
        ]
        assert readback == records
        validate(readback)
        summary["written"] = 90
        summary["disk_readback"] = "passed"
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
