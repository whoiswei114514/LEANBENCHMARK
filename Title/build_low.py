"""Generate 150 original low-tier proof candidates in 30 disclosed families.

MIT License. Copyright (c) 2026 LEANBENCHMARK contributors.

The tasks are original formulations of standard elementary mathematics, not
claims of new mathematical discoveries or copied examination questions.
Five modest parameter variants share each family's proof structure.

Run with the repository Python environment:
    python -B Title/build_low.py
    python -B Title/build_low.py --check-only

Only this script and Title/low/bench-low-*.json belong to this generator.
Validation below is schema/policy/data validation, NOT Lean elaboration.
The main curator must compile every exact target and proof, audit its axioms,
and record a live receipt before changing candidate to ready.
"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import json
from math import comb
from pathlib import Path
import sys
from textwrap import dedent


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "low"
DATE = "2026-09-17"
LEAN = "leanprover/lean4:v4.33.1"
MATHLIB = "0df444a360eaa60ab8c11dca51a86af692955474"
GENERATOR = "Title/build_low.py"
EXPECTED_COUNT = 150
EXPECTED_FAMILIES = 30
VARIANTS = 5

# Keep the generator ASCII while emitting genuine Lean logical notation.
AND = "\u2227"
IFF = "\u2194"
LE = "\u27e8"
RE = "\u27e9"
DOT = "\u00b7"
TURNSTILE = "\u22a2"
SUBZERO = "\u2080"


def lean(text: str) -> str:
    return (
        dedent(text).strip()
        .replace("@and", AND)
        .replace("@iff", IFF)
        .replace("@ltup", LE)
        .replace("@rtup", RE)
        .replace("@dot", DOT)
        .replace("@goal", TURNSTILE)
        .replace("@zero", SUBZERO)
    )


FAMILIES: dict[str, dict] = {}
TASKS: list[dict] = []


def family(
    key: str,
    topic: str,
    title: str,
    structure: str,
    rationale: str,
    method_group: str,
    lemmas: list[str],
    api_paths: list[str] | None = None,
) -> None:
    assert key not in FAMILIES
    FAMILIES[key] = {
        "topic": topic,
        "title": title,
        "structure": structure,
        "rationale": rationale,
        "method_group": method_group,
        "lemmas": lemmas,
        "api_paths": api_paths or [],
    }


def task(key: str, variant: int, parameters: dict, prose: str, formal: str, proof: str) -> None:
    f = FAMILIES[key]
    family_id = f"low-{key}"
    label = ", ".join(f"{name}={value}" for name, value in parameters.items())
    TASKS.append(
        {
            "id": f"bench-low-{key}-{variant:02d}",
            "tier": "low",
            "title": f"{f['title']} ({label})",
            "statement": prose,
            "formal_statement": lean(formal),
            "reference_proof": lean(proof),
            "imports": ["Mathlib"],
            "status": "candidate",
            "full_eligible": True,
            "family": family_id,
            "variant": variant,
            "parameters": parameters,
            "shared_proof_structure": {
                "description": f["structure"],
                "variants_in_family": VARIANTS,
                "method_group": f["method_group"],
                "independent_instances": False,
                "split_group": family_id,
                "split_policy": "Keep every variant of this family in the same split.",
                "disclosure": (
                    "Deterministic parameter expansion of one mathematical family. "
                    "Related families can also use the same algebraic or induction methods; "
                    "neither distinct files nor distinct titles imply independent reasoning."
                ),
            },
            "difficulty_review": {
                "actor": "AI curator",
                "rationale": (
                    f["rationale"]
                    + " Accepted as a low-tier Gaokao-final-proof-style component by "
                    "AI rubric judgment, not as an authenticated full exam question. "
                    "No empirical solver difficulty measurement has been performed."
                ),
                "empirical": False,
                "date": DATE,
            },
            "source": {
                "kind": "original",
                "title": "Original LEANBENCHMARK elementary proof task and reference term",
                "license": "MIT",
                "attribution": (
                    "AI curator: original task wording, formalization, reference term, "
                    "and generator under the user's benchmark rubric. Standard mathematical "
                    "identities are not claimed as novel discoveries. No exam text was copied."
                ),
                "created_at": DATE,
                "upstream_notice": (
                    "Imported Mathlib is a separate Apache-2.0 dependency; "
                    "MIT applies to the original benchmark contribution."
                ),
            },
            "tags": [
                f["topic"],
                f"family:{family_id}",
                f"variant:{variant:02d}",
                f"shared-proof-structure:{family_id}",
                f"method-group:{f['method_group']}",
                "parameterized-original",
                "not-independent-diversity",
                "gaokao-final-proof-style-component",
                "difficulty:ai-rubric-only",
                "proof-regime:library-assisted",
                "live-compile:pending",
                "lean:v4.33.1",
                f"mathlib:{MATHLIB}",
            ],
            "readiness_notes": (
                "The formal statement is intended as a closed Prop and is the exact prose "
                "target, including all boundary and equality claims. Candidate only: "
                "no live Lean elaboration or axiom audit is claimed. full_eligible records "
                "AI difficulty acceptance only and does not bypass status=ready. The main "
                "curator must compile the unchanged statement and reference proof on the "
                "pinned environment and retain a real receipt before readiness or Astra use."
            ),
            "verification": {
                "state": "not_run",
                "live_proof_pass": None,
                "required_before_ready": [
                    "closed Prop elaboration with autoImplicit=false",
                    "exact reference_proof kernel compilation",
                    "allowlisted-axiom audit with live receipt",
                ],
            },
            "environment": {"lean_toolchain": LEAN, "mathlib_revision": MATHLIB},
            "reference_lemmas": f["lemmas"],
            "api_references": [
                f"https://github.com/leanprover-community/mathlib4/blob/{MATHLIB}/{path}"
                for path in f["api_paths"]
            ],
            "origin": "original",
            "lean_project": "mathlib",
            "generator": GENERATOR,
        }
    )


def inequalities() -> None:
    family(
        "constrained-quadratic",
        "inequality-equality",
        "Sharp quadratic minimum on a line",
        "Eliminate the linear constraint, expose (x-k*y)^2, and prove both equality directions.",
        "Requires a sharp constrained bound and its necessary-and-sufficient equality condition.",
        "quadratic-sos-equality",
        ["sq_nonneg", "mul_eq_zero"],
    )
    family(
        "three-coordinate-cauchy",
        "inequality-equality",
        "Three-coordinate sharp weighted projection bound",
        "Use three pairwise square deficits; equality forces two independent proportionalities.",
        "A multivariable estimate must be sharpened to a complete equality classification.",
        "quadratic-sos-equality",
        ["sq_nonneg", "mul_eq_zero"],
    )
    family(
        "quadratic-discriminant",
        "inequality-classification",
        "Classify globally nonnegative quadratics",
        "Test the vertex for necessity and complete a square for sufficiency.",
        "A quantified global inequality is equivalent to a coefficient condition; both directions matter.",
        "vertex-and-square",
        ["sq_nonneg"],
    )
    family(
        "reciprocal-minimum",
        "inequality-equality",
        "Exact minimum of a reciprocal quadratic",
        "Clear a strictly positive denominator; the gap is (x-a)^2 and vanishes only at a.",
        "Combines domain control, a sharp rational inequality, and an exact minimizer.",
        "reciprocal-quadratic-extrema",
        ["le_div_iff\u2080", "div_eq_iff", "sq_nonneg", "mul_eq_zero"],
        ["Mathlib/Algebra/Order/Field/Basic.lean"],
    )
    family(
        "power-chebyshev",
        "symmetric-inequality",
        "Three-variable power correlation inequality",
        "Establish pairwise power monotonicity, then sum nonnegative difference products.",
        "Requires an auxiliary monotonicity argument and a symmetric power inequality, not one square.",
        "power-order-and-pairwise-products",
        ["mul_le_mul", "mul_nonneg", "mul_nonneg_of_nonpos_of_nonpos", "pow_succ"],
    )
    family(
        "lagrange-deficit",
        "inequality-equality",
        "Weighted Lagrange inequality and determinant equality",
        "Expand the degree-four deficit as k*(a*y-b*x)^2 and characterize its zero set.",
        "A four-variable inequality includes all degenerate vector cases and an iff equality statement.",
        "lagrange-sos-equality",
        ["sq_nonneg", "mul_eq_zero"],
    )
    for v, k in enumerate(range(2, 7), 1):
        task(
            "constrained-quadratic", v, {"weight": k},
            f"For all real x,y,s with x+y=s, prove {k}*s^2 <= "
            f"{k+1}*(x^2+{k}*y^2). Prove equality holds if and only if x={k}*y. "
            "No sign condition is imposed on x,y,s.",
            f"""
            forall x y s : Real, x + y = s ->
              {k}*s^2 <= {k+1}*(x^2+{k}*y^2) @and
              ({k}*s^2 = {k+1}*(x^2+{k}*y^2) @iff x = {k}*y)
            """,
            f"""
            by
              intro x y s hs
              subst s
              constructor
              @dot nlinarith only [sq_nonneg (x-{k}*y)]
              @dot constructor
                @dot intro he
                  have hz : (x-{k}*y)*(x-{k}*y) = 0 := by nlinarith only [he]
                  rcases mul_eq_zero.mp hz with h | h <;> linarith only [h]
                @dot intro he
                  rw [he]
                  ring
            """,
        )
        c = 1 + k*k + (k+1)*(k+1)
        task(
            "three-coordinate-cauchy", v, {"second_weight": k, "third_weight": k+1},
            f"For all real x,y,z, prove (x+{k}*y+{k+1}*z)^2 <= "
            f"{c}*(x^2+y^2+z^2). Prove equality holds exactly when "
            f"y={k}*x and z={k+1}*x, including the zero vector.",
            f"""
            forall x y z : Real,
              (x+{k}*y+{k+1}*z)^2 <= {c}*(x^2+y^2+z^2) @and
              ((x+{k}*y+{k+1}*z)^2 = {c}*(x^2+y^2+z^2) @iff
                y = {k}*x @and z = {k+1}*x)
            """,
            f"""
            by
              intro x y z
              have ha := sq_nonneg ({k}*x-y)
              have hb := sq_nonneg ({k+1}*x-z)
              have hc := sq_nonneg ({k+1}*y-{k}*z)
              constructor
              @dot nlinarith only [ha, hb, hc]
              @dot constructor
                @dot intro he
                  have hy0 : ({k}*x-y)*({k}*x-y) = 0 := by
                    nlinarith only [he, ha, hb, hc]
                  have hz0 : ({k+1}*x-z)*({k+1}*x-z) = 0 := by
                    nlinarith only [he, ha, hb, hc]
                  constructor
                  @dot rcases mul_eq_zero.mp hy0 with h | h <;> linarith only [h]
                  @dot rcases mul_eq_zero.mp hz0 with h | h <;> linarith only [h]
                @dot rintro @ltuphy, hz@rtup
                  rw [hy, hz]
                  ring
            """,
        )
        task(
            "quadratic-discriminant", v, {"leading_coefficient": k},
            f"For all real coefficients b,c, prove that {k}*x^2+b*x+c is nonnegative "
            f"for every real x if and only if b^2 <= {4*k}*c. Include the zero-discriminant boundary.",
            f"""
            forall b c : Real,
              (forall x : Real, 0 <= {k}*x^2+b*x+c) @iff b^2 <= {4*k}*c
            """,
            f"""
            by
              intro b c
              constructor
              @dot intro h
                have hv := h (-b/{2*k})
                nlinarith only [hv]
              @dot intro h x
                nlinarith only [h, sq_nonneg ({2*k}*x+b)]
            """,
        )
        task(
            "reciprocal-minimum", v, {"a": k},
            f"For every positive real x, prove {2*k} <= (x^2+{k*k})/x "
            f"and prove (x^2+{k*k})/x={2*k} if and only if x={k}.",
            f"""
            forall x : Real, 0 < x ->
              {2*k} <= (x^2+{k*k})/x @and
              ((x^2+{k*k})/x = {2*k} @iff x = {k})
            """,
            f"""
            by
              intro x hx
              constructor
              @dot apply (le_div_iff@zero hx).2
                nlinarith only [sq_nonneg (x-{k})]
              @dot constructor
                @dot intro he
                  have hm := (div_eq_iff (ne_of_gt hx)).mp he
                  have hz : (x-{k})*(x-{k}) = 0 := by nlinarith only [hm]
                  rcases mul_eq_zero.mp hz with h | h <;> linarith only [h]
                @dot intro he
                  subst x
                  norm_num
            """,
        )
        task(
            "power-chebyshev", v, {"power": k},
            f"For all nonnegative real x,y,z, prove "
            f"(x+y+z)*(x^{k}+y^{k}+z^{k}) <= 3*(x^{k+1}+y^{k+1}+z^{k+1}).",
            f"""
            forall x y z : Real, 0 <= x -> 0 <= y -> 0 <= z ->
              (x+y+z)*(x^{k}+y^{k}+z^{k}) <= 3*(x^{k+1}+y^{k+1}+z^{k+1})
            """,
            f"""
            by
              intro x y z hx hy hz
              have hp : forall (a b : Real), 0 <= a -> a <= b ->
                  forall m : Nat, a^m <= b^m := by
                intro a b ha hab m
                have hb : 0 <= b := le_trans ha hab
                induction m with
                | zero => simp
                | succ m ih =>
                  rw [pow_succ, pow_succ]
                  exact mul_le_mul ih hab ha (pow_nonneg hb m)
              have hd : forall a b : Real, 0 <= a -> 0 <= b ->
                  0 <= (a-b)*(a^{k}-b^{k}) := by
                intro a b ha hb
                rcases le_total a b with hab | hba
                @dot exact mul_nonneg_of_nonpos_of_nonpos
                    (sub_nonpos.mpr hab) (sub_nonpos.mpr (hp a b ha hab {k}))
                @dot exact mul_nonneg
                    (sub_nonneg.mpr hba) (sub_nonneg.mpr (hp b a hb hba {k}))
              nlinarith only [hd x y hx hy, hd y z hy hz, hd z x hz hx]
            """,
        )
        task(
            "lagrange-deficit", v, {"weight": k},
            f"For all real a,b,x,y, prove (a*x+{k}*b*y)^2 <= "
            f"(a^2+{k}*b^2)*(x^2+{k}*y^2), with equality if and only if a*y=b*x. "
            "No nonzero-coordinate assumptions may be added.",
            f"""
            forall a b x y : Real,
              (a*x+{k}*b*y)^2 <= (a^2+{k}*b^2)*(x^2+{k}*y^2) @and
              ((a*x+{k}*b*y)^2 = (a^2+{k}*b^2)*(x^2+{k}*y^2) @iff a*y = b*x)
            """,
            f"""
            by
              intro a b x y
              constructor
              @dot nlinarith only [sq_nonneg (a*y-b*x)]
              @dot constructor
                @dot intro he
                  have hz : (a*y-b*x)*(a*y-b*x) = 0 := by nlinarith only [he]
                  rcases mul_eq_zero.mp hz with h | h <;> linarith only [h]
                @dot intro he
                  have hz : (a*y-b*x)^2 = 0 := by rw [he]; ring
                  nlinarith only [hz]
            """,
        )


def recurrences() -> None:
    family(
        "affine-fixed-point", "recurrence",
        "Affine recurrence through its fixed point",
        "Translate the recurrence by its fixed point, then induct on a geometric closed form.",
        "The initial value is arbitrary; every time index, not just several computed terms, is required.",
        "first-order-geometric-induction", ["pow_succ"],
    )
    family(
        "quadratic-increments", "recurrence",
        "Recover a quadratic from changing increments",
        "Induct while normalizing natural-index casts and the discrete quadratic difference.",
        "A variable increment must be accumulated into a parameterized polynomial closed form.",
        "polynomial-recurrence-induction", ["Nat.cast_add", "Nat.cast_one"],
    )
    family(
        "alternating-affine", "recurrence",
        "Closed form and two-step periodicity",
        "Induct on a signed geometric formula and separately establish exact two-step periodicity.",
        "The task requires both the parity-sensitive formula and periodicity for arbitrary initial data.",
        "first-order-geometric-induction", ["pow_succ"],
    )
    family(
        "distinct-root-recurrence", "recurrence",
        "A second-order recurrence with distinct roots",
        "Use a strengthened induction hypothesis for two consecutive values.",
        "Two initial conditions and a genuine second-order recurrence must yield one global closed form.",
        "second-order-pair-induction", ["pow_succ"],
    )
    family(
        "repeated-root-recurrence", "recurrence",
        "A repeated-root recurrence with arbitrary initial parameter",
        "Maintain consecutive closed forms containing both a linear index factor and a geometric factor.",
        "The repeated characteristic root introduces an index multiplier absent from a simple geometric sequence.",
        "second-order-pair-induction", ["pow_succ", "Nat.cast_add"],
    )
    family(
        "fractional-linear-recurrence", "recurrence",
        "Linearize a fractional recurrence",
        "Induct on the reciprocal closed form and prove every denominator used is positive.",
        "A nonlinear rational update must be solved exactly with all denominator obligations handled.",
        "reciprocal-recurrence-induction", ["div_eq_iff", "Nat.cast_add", "Nat.cast_one"],
    )
    for v, k in enumerate(range(2, 7), 1):
        task(
            "affine-fixed-point", v, {"multiplier": k},
            f"Let u be a real sequence and a any real number. If u(0)=a and "
            f"u(n+1)={k}*u(n)+{k-1} for every natural n, prove "
            f"u(n)=(a+1)*{k}^n-1 for every natural n, including n=0.",
            f"""
            forall (u : Nat -> Real) (a : Real), u 0 = a ->
              (forall n : Nat, u (n+1) = {k}*u n+{k-1}) ->
              forall n : Nat, u n = (a+1)*({k} : Real)^n-1
            """,
            """
            by
              intro u a h0 hs n
              induction n with
              | zero => simpa using h0
              | succ n ih =>
                rw [hs, ih]
                simp only [Nat.succ_eq_add_one, pow_succ]
                ring
            """,
        )
        task(
            "quadratic-increments", v, {"quadratic_coefficient": k},
            f"For a real sequence u and a real a, assume u(0)=a and "
            f"u(n+1)=u(n)+{2*k}*n+{k+1} for every natural n, with n read as a real "
            f"in the arithmetic. Prove u(n)=a+{k}*n^2+n for every natural n.",
            f"""
            forall (u : Nat -> Real) (a : Real), u 0 = a ->
              (forall n : Nat, u (n+1) = u n+{2*k}*(n : Real)+{k+1}) ->
              forall n : Nat, u n = a+{k}*(n : Real)^2+(n : Real)
            """,
            """
            by
              intro u a h0 hs n
              induction n with
              | zero => simpa using h0
              | succ n ih =>
                rw [hs, ih]
                simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                ring
            """,
        )
        task(
            "alternating-affine", v, {"reflection_sum": k},
            f"Let u(0)=a for an arbitrary real a, and suppose u(n+1)={k}-u(n) "
            f"for every natural n. Prove, for every natural n, both "
            f"2*u(n)={k}+(2*a-{k})*(-1)^n and u(n+2)=u(n).",
            f"""
            forall (u : Nat -> Real) (a : Real), u 0 = a ->
              (forall n : Nat, u (n+1) = {k}-u n) ->
              forall n : Nat,
                2*u n = {k}+(2*a-{k})*(-1 : Real)^n @and u (n+2) = u n
            """,
            f"""
            by
              intro u a h0 hs
              have hf : forall n : Nat, 2*u n = {k}+(2*a-{k})*(-1 : Real)^n := by
                intro n
                induction n with
                | zero => simp [h0]; ring
                | succ n ih =>
                  rw [hs]
                  simp only [Nat.succ_eq_add_one, pow_succ]
                  nlinarith only [ih]
              intro n
              constructor
              @dot exact hf n
              @dot rw [show n+2 = (n+1)+1 by omega, hs, hs]
                ring
            """,
        )
        task(
            "distinct-root-recurrence", v, {"root": k},
            f"If a real sequence u satisfies u(0)=2, u(1)={k+1}, and "
            f"u(n+2)={k+1}*u(n+1)-{k}*u(n) for every natural n, prove "
            f"u(n)={k}^n+1 for all natural n.",
            f"""
            forall u : Nat -> Real, u 0 = 2 -> u 1 = {k+1} ->
              (forall n : Nat, u (n+2) = {k+1}*u (n+1)-{k}*u n) ->
              forall n : Nat, u n = ({k} : Real)^n+1
            """,
            f"""
            by
              intro u h0 h1 hs
              have hp : forall n : Nat,
                  u n = ({k} : Real)^n+1 @and u (n+1) = ({k} : Real)^(n+1)+1 := by
                intro n
                induction n with
                | zero => constructor <;> norm_num [h0, h1]
                | succ n ih =>
                  constructor
                  @dot exact ih.2
                  @dot rw [hs n, ih.1, ih.2]
                    simp only [Nat.succ_eq_add_one, pow_succ]
                    ring
              intro n
              exact (hp n).1
            """,
        )
        task(
            "repeated-root-recurrence", v, {"root": k},
            f"For a real sequence u and arbitrary real a, assume u(0)=a, "
            f"u(1)={k}*(a+1), and u(n+2)={2*k}*u(n+1)-{k*k}*u(n) "
            f"for all natural n. Prove u(n)=(n+a)*{k}^n for every natural n, "
            "where the index in n+a is cast to a real.",
            f"""
            forall (u : Nat -> Real) (a : Real), u 0 = a -> u 1 = {k}*(a+1) ->
              (forall n : Nat, u (n+2) = {2*k}*u (n+1)-{k*k}*u n) ->
              forall n : Nat, u n = ((n : Real)+a)*({k} : Real)^n
            """,
            f"""
            by
              intro u a h0 h1 hs
              have hp : forall n : Nat,
                  u n = ((n : Real)+a)*({k} : Real)^n @and
                  u (n+1) = ((n : Real)+1+a)*({k} : Real)^(n+1) := by
                intro n
                induction n with
                | zero =>
                  constructor
                  @dot simpa using h0
                  @dot norm_num
                    nlinarith only [h1]
                | succ n ih =>
                  constructor
                  @dot simpa only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one] using ih.2
                  @dot rw [hs n, ih.1, ih.2]
                    simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one, pow_succ]
                    ring
              intro n
              exact (hp n).1
            """,
        )
        task(
            "fractional-linear-recurrence", v, {"feedback": k},
            f"Let u be a real sequence with u(0)=1 and "
            f"u(n+1)=u(n)/(1+{k}*u(n)) for every natural n. Prove "
            f"u(n)=1/(1+{k}*n) for every natural n, where n in the denominator is real.",
            f"""
            forall u : Nat -> Real, u 0 = 1 ->
              (forall n : Nat, u (n+1) = u n/(1+{k}*u n)) ->
              forall n : Nat, u n = 1/(1+{k}*(n : Real))
            """,
            f"""
            by
              intro u h0 hs n
              induction n with
              | zero => simpa using h0
              | succ n ih =>
                rw [hs, ih]
                simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                have hn : (0 : Real) < 1+{k}*(n : Real) := by positivity
                have hn1 : (0 : Real) < 1+{k}*((n : Real)+1) := by positivity
                have hd : (0 : Real) < 1+{k}*(1/(1+{k}*(n : Real))) := by positivity
                apply (div_eq_iff (ne_of_gt hd)).2
                field_simp [ne_of_gt hn, ne_of_gt hn1]
                <;> ring
            """,
        )


def finite_sums() -> None:
    family(
        "arithmetic-square-sum", "finite-sum",
        "Sum the squares of an arithmetic progression",
        "Induct on the finite sum and match its cubic closed-form difference without natural subtraction.",
        "The progression is squared before summing, so both quadratic and linear moment terms are needed.",
        "polynomial-sum-induction", ["Finset.sum_range_succ", "Nat.cast_add"],
    )
    family(
        "shifted-cube-sum", "finite-sum",
        "A shifted sum of cubes",
        "Induct on a quartic endpoint difference, retaining the lower-end correction.",
        "The exact lower endpoint and the empty sum must agree with a degree-four expression.",
        "polynomial-sum-induction", ["Finset.sum_range_succ", "Nat.cast_add"],
    )
    family(
        "arithmetic-geometric-sum", "finite-sum",
        "A finite arithmetic-geometric sum",
        "Expand one sum term and one geometric step; use a denominator-free endpoint identity.",
        "The index weight prevents direct application of the unweighted geometric-series formula.",
        "weighted-geometric-sum-induction", ["Finset.sum_range_succ", "pow_succ"],
    )
    family(
        "reciprocal-telescoping", "finite-sum",
        "An exact rational telescoping sum",
        "Split the last reciprocal product and clear positive endpoint denominators.",
        "Requires an exact rational sum for every length, including the empty case.",
        "rational-sum-induction", ["Finset.sum_range_succ", "Nat.cast_add"],
    )
    family(
        "alternating-arithmetic-sum", "finite-sum",
        "A parity-sensitive arithmetic sum",
        "Induct on an alternating weighted sum and retain the signed terminal correction.",
        "A single formula must cover both parities and the empty sum without a weaker bound.",
        "weighted-geometric-sum-induction", ["Finset.sum_range_succ", "pow_succ"],
    )
    family(
        "nested-arithmetic-sum", "finite-sum",
        "Evaluate a triangular nested sum",
        "First establish the inner arithmetic sum, then induct on the outer sum.",
        "Two linked finite-sum identities and correct triangular indexing are required.",
        "nested-polynomial-sum-induction", ["Finset.sum_range_succ", "Nat.cast_add"],
    )
    for v, k in enumerate(range(2, 7), 1):
        task(
            "arithmetic-square-sum", v, {"step": k},
            f"For each natural n, prove 6*sum(( {k}*i+1 )^2, 0<=i<n) = "
            f"{k*k}*n*(n-1)*(2*n-1)+{6*k}*n*(n-1)+6*n. "
            "The sum and every index in this arithmetic are real; n-1 is real subtraction. "
            "The identity includes n=0.",
            f"""
            forall n : Nat,
              6*(Finset.range n).sum (fun i => ({k}*(i : Real)+1)^2) =
                {k*k}*(n : Real)*((n : Real)-1)*(2*(n : Real)-1) +
                {6*k}*(n : Real)*((n : Real)-1)+6*(n : Real)
            """,
            """
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                simp only [Finset.sum_range_succ, Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                nlinarith only [ih]
            """,
        )
        task(
            "shifted-cube-sum", v, {"start": k},
            f"For every natural n, prove 4*sum((i+{k})^3, 0<=i<n) = "
            f"(n+{k})^2*(n+{k}-1)^2-{k*k*(k-1)*(k-1)}. "
            "All summands and endpoint arithmetic are real, and n=0 is included.",
            f"""
            forall n : Nat,
              4*(Finset.range n).sum (fun i => ((i : Real)+{k})^3) =
                ((n : Real)+{k})^2*((n : Real)+{k}-1)^2-{k*k*(k-1)*(k-1)}
            """,
            """
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                simp only [Finset.sum_range_succ, Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                nlinarith only [ih]
            """,
        )
        task(
            "arithmetic-geometric-sum", v, {"ratio": k},
            f"For every natural n, evaluate the real finite sum by proving "
            f"{(k-1)**2}*sum((i+1)*{k}^i, 0<=i<n) = "
            f"1-(n+1)*{k}^n+n*{k}^(n+1). Include the empty sum at n=0.",
            f"""
            forall n : Nat,
              {(k-1)**2}*(Finset.range n).sum (fun i => ((i : Real)+1)*({k} : Real)^i) =
                1-((n : Real)+1)*({k} : Real)^n+(n : Real)*({k} : Real)^(n+1)
            """,
            """
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                simp only [Finset.sum_range_succ, Nat.succ_eq_add_one,
                  Nat.cast_add, Nat.cast_one, pow_succ] at ih @goal
                nlinarith only [ih]
            """,
        )
        task(
            "reciprocal-telescoping", v, {"start": k},
            f"For every natural n, prove the real identity "
            f"sum(1/((i+{k})*(i+{k}+1)), 0<=i<n) = 1/{k}-1/(n+{k}). "
            "All denominators are positive, and the statement includes n=0.",
            f"""
            forall n : Nat,
              (Finset.range n).sum (fun i =>
                (1 : Real)/(((i : Real)+{k})*((i : Real)+{k}+1))) =
                (1 : Real)/{k}-1/((n : Real)+{k})
            """,
            f"""
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                rw [Finset.sum_range_succ, ih]
                simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                have h0 : (0 : Real) < (n : Real)+{k} := by positivity
                have h1 : (0 : Real) < (n : Real)+{k}+1 := by positivity
                have h2 : (0 : Real) < (n : Real)+1+{k} := by positivity
                field_simp [ne_of_gt h0, ne_of_gt h1, ne_of_gt h2]
                <;> ring
            """,
        )
        task(
            "alternating-arithmetic-sum", v, {"offset": k},
            f"For every natural n, prove the real identity "
            f"2*sum((-1)^i*(2*i+{k}), 0<=i<n) = "
            f"{k-1}-(-1)^n*(2*n+{k-1}). This one formula must hold for both parities and n=0.",
            f"""
            forall n : Nat,
              2*(Finset.range n).sum (fun i => (-1 : Real)^i*(2*(i : Real)+{k})) =
                {k-1}-(-1 : Real)^n*(2*(n : Real)+{k-1})
            """,
            """
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                simp only [Finset.sum_range_succ, Nat.succ_eq_add_one,
                  Nat.cast_add, Nat.cast_one, pow_succ]
                nlinarith only [ih]
            """,
        )
        task(
            "nested-arithmetic-sum", v, {"inner_step": k},
            f"For every natural n, prove 6*sum(sum({k}*j+1, 0<=j<i), 0<=i<n) = "
            f"n*(n-1)*({k}*(n-2)+3). Both sums are real sums, and n-1 and n-2 "
            "mean real subtraction. Include n=0 and n=1.",
            f"""
            forall n : Nat,
              6*(Finset.range n).sum (fun i =>
                (Finset.range i).sum (fun j => {k}*(j : Real)+1)) =
                (n : Real)*((n : Real)-1)*({k}*((n : Real)-2)+3)
            """,
            f"""
            by
              have hi : forall m : Nat,
                  2*(Finset.range m).sum (fun j => {k}*(j : Real)+1) =
                  {k}*(m : Real)*((m : Real)-1)+2*(m : Real) := by
                intro m
                induction m with
                | zero => norm_num
                | succ m ih =>
                  simp only [Finset.sum_range_succ, Nat.succ_eq_add_one,
                    Nat.cast_add, Nat.cast_one]
                  nlinarith only [ih]
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                simp only [Finset.sum_range_succ, Nat.succ_eq_add_one,
                  Nat.cast_add, Nat.cast_one]
                nlinarith only [ih, hi n]
            """,
        )


def divisibility() -> None:
    family(
        "first-order-power-congruence", "divisibility-induction",
        "A first-order power congruence modulo a square",
        "Construct the next quotient as a*z+n in an induction on the power.",
        "A modulus-square congruence retains a linear exponent term; the witness is constructed uniformly.",
        "constructive-congruence-induction", ["pow_succ", "Nat.cast_add"],
    )
    family(
        "signed-power-difference", "divisibility-induction",
        "Divisibility of a signed power difference",
        "Construct the next quotient from the current quotient and the signed power.",
        "The proof must handle every exponent and alternating signs, not a finite modular check.",
        "constructive-congruence-induction", ["pow_succ"],
    )
    family(
        "consecutive-triple", "divisibility-induction",
        "Six divides a moving product of three integers",
        "First inductively construct an evenness witness for adjacent factors, then lift a triple-product quotient.",
        "Two coupled constructive divisibility arguments establish a universal factorial-type result.",
        "nested-divisibility-induction", ["Nat.cast_add", "Nat.cast_one"],
    )
    family(
        "iterated-squaring-congruence", "divisibility-induction",
        "A growing power-of-two divisor",
        "After squaring the previous congruence, update its quotient as z+2^(n+1)*z^2.",
        "Both the exponent and the divisor grow with n; induction must preserve a strengthened congruence.",
        "squaring-congruence-lift", ["pow_succ", "pow_mul"],
    )
    pairs = [(2, 1), (3, 2), (4, 3), (5, 2), (7, 3)]
    for v, k in enumerate(range(2, 7), 1):
        base = k+1
        task(
            "first-order-power-congruence", v, {"base": base},
            f"For every natural n, prove that the integer {(base-1)**2} divides "
            f"{base}^n-1-{base-1}*n. Here powers and subtraction are in the integers "
            "and the natural index n is cast to an integer. Construct the quotient inductively.",
            f"""
            forall n : Nat, Dvd.dvd ({(base-1)**2} : Int)
              (({base} : Int)^n-1-(n : Int)*{base-1})
            """,
            f"""
            by
              intro n
              induction n with
              | zero => exact @ltup0, by norm_num@rtup
              | succ n ih =>
                obtain @ltupz, hz@rtup := ih
                refine @ltup{base}*z+(n : Int), ?_@rtup
                simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one, pow_succ]
                nlinarith only [hz]
            """,
        )
        a, b = pairs[v-1]
        task(
            "signed-power-difference", v, {"positive_base": a, "negative_magnitude": b},
            f"For every natural n, prove that {a+b} divides the integer "
            f"{a}^n-(-{b})^n. Give an induction valid for both even and odd n and for n=0.",
            f"""
            forall n : Nat, Dvd.dvd ({a+b} : Int)
              (({a} : Int)^n-(-{b} : Int)^n)
            """,
            f"""
            by
              intro n
              induction n with
              | zero => exact @ltup0, by norm_num@rtup
              | succ n ih =>
                obtain @ltupz, hz@rtup := ih
                refine @ltup{a}*z+(-{b} : Int)^n, ?_@rtup
                simp only [pow_succ]
                nlinarith only [hz]
            """,
        )
        task(
            "consecutive-triple", v, {"start_shift": k},
            f"For every natural n, prove 6 divides (n+{k})*(n+{k+1})*(n+{k+2}) "
            "in the integers. Construct divisibility witnesses by induction, including an "
            "auxiliary witness that every product m*(m+1) is even for natural m.",
            f"""
            forall n : Nat, Dvd.dvd (6 : Int)
              (((n : Int)+{k})*((n : Int)+{k+1})*((n : Int)+{k+2}))
            """,
            f"""
            by
              have hp : forall m : Nat, exists t : Int, (m : Int)*((m : Int)+1) = 2*t := by
                intro m
                induction m with
                | zero => exact @ltup0, by norm_num@rtup
                | succ m ih =>
                  obtain @ltupt, ht@rtup := ih
                  refine @ltupt+(m : Int)+1, ?_@rtup
                  simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                  nlinarith only [ht]
              intro n
              induction n with
              | zero => exact @ltup{k*(k+1)*(k+2)//6}, by norm_num@rtup
              | succ n ih =>
                obtain @ltupz, hz@rtup := ih
                obtain @ltupt, ht@rtup := hp (n+{k+1})
                refine @ltupz+t, ?_@rtup
                norm_num only [Nat.cast_add, Nat.cast_ofNat] at ht
                simp only [Nat.succ_eq_add_one, Nat.cast_add, Nat.cast_one]
                nlinarith only [hz, ht]
            """,
        )
        a = 4*v+1
        task(
            "iterated-squaring-congruence", v, {"base": a},
            f"For every natural n, prove that 2^(n+2) divides {a}^(2^n)-1 in the integers. "
            "The exponent 2^n is natural. In particular, the power-of-two divisor must grow with n.",
            f"""
            forall n : Nat, Dvd.dvd ((2 : Int)^(n+2)) (({a} : Int)^((2 : Nat)^n)-1)
            """,
            f"""
            by
              intro n
              induction n with
              | zero => exact @ltup{v}, by norm_num@rtup
              | succ n ih =>
                obtain @ltupz, hz@rtup := ih
                have ha : ({a} : Int)^((2 : Nat)^n) = (2 : Int)^(n+2)*z+1 := by
                  linarith only [hz]
                refine @ltupz+(2 : Int)^(n+1)*z^2, ?_@rtup
                rw [pow_succ (2 : Nat) n, pow_mul, ha]
                simp only [Nat.succ_eq_add_one, pow_succ]
                ring
            """,
        )


def combinatorics() -> None:
    api = ["Mathlib/Data/Nat/Choose/Basic.lean", "Mathlib/Data/Nat/Choose/Sum.lean"]
    family(
        "hockey-stick", "combinatorial-identity",
        "An entire diagonal of Pascal's triangle",
        "Induct on the length and use Pascal's identity at the moving endpoint.",
        "A variable-length binomial sum is evaluated exactly, including the empty range.",
        "pascal-sum-induction",
        ["Finset.sum_range_succ", "Nat.choose_succ_succ'"], api,
    )
    family(
        "weighted-hockey-stick", "combinatorial-identity",
        "A linearly weighted diagonal of Pascal's triangle",
        "Combine the distinguished-element identity with Pascal's recursion inside an induction.",
        "The summand has an index weight, so the unweighted hockey-stick identity alone is insufficient.",
        "pascal-sum-induction",
        ["Finset.sum_range_succ", "Nat.choose_succ_succ'", "Nat.add_one_mul_choose_eq"], api,
    )
    family(
        "marked-vandermonde", "combinatorial-identity",
        "A marked Vandermonde convolution",
        "Move a marked-element factor through the binomial coefficient, distribute the sum, and use Vandermonde.",
        "A constrained convolution with a distinguished selection is reduced by an explicit algebraic transformation. "
        "Reuse of Mathlib's unmarked Vandermonde theorem is disclosed, not claimed as a from-scratch proof.",
        "marked-binomial-sum",
        ["Nat.add_one_mul_choose_eq", "Finset.sum_congr", "Finset.mul_sum", "Nat.add_choose_eq"],
        ["Mathlib/Data/Nat/Choose/Basic.lean", "Mathlib/Data/Nat/Choose/Vandermonde.lean"],
    )
    family(
        "colored-binomial-moment", "combinatorial-identity",
        "A colored binomial sum and its marked first moment",
        "Specialize the binomial theorem, then reduce the marked first moment term by term.",
        "Both the weighted row sum and its first-moment identity are required. "
        "The binomial theorem is reused as a named library result, not silently reconstructed.",
        "marked-binomial-sum",
        ["add_pow", "Nat.add_one_mul_choose_eq", "Finset.mul_sum", "Finset.sum_congr"], api,
    )
    for v, k in enumerate(range(2, 7), 1):
        task(
            "hockey-stick", v, {"diagonal": k},
            f"For every natural n, prove sum(C(i+{k},{k}), 0<=i<n) = C(n+{k},{k+1}), "
            "where C is the natural binomial coefficient, zero when its lower argument exceeds "
            "its upper argument. Include the empty sum at n=0.",
            f"""
            forall n : Nat,
              (Finset.range n).sum (fun i => Nat.choose (i+{k}) {k}) =
                Nat.choose (n+{k}) {k+1}
            """,
            f"""
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                rw [Finset.sum_range_succ, ih]
                simp only [Nat.succ_eq_add_one]
                rw [show n+1+{k} = (n+{k})+1 by omega,
                  Nat.choose_succ_succ' (n+{k}) {k}]
                omega
            """,
        )
        task(
            "weighted-hockey-stick", v, {"diagonal": k},
            f"For every natural n, prove "
            f"sum((i+{k+1})*C(i+{k},{k}), 0<=i<n) = {k+1}*C(n+{k+1},{k+2}), "
            "where C denotes the natural binomial coefficient. Include n=0.",
            f"""
            forall n : Nat,
              (Finset.range n).sum (fun i => (i+{k}+1)*Nat.choose (i+{k}) {k}) =
                {k+1}*Nat.choose (n+{k}+1) {k+2}
            """,
            f"""
            by
              intro n
              induction n with
              | zero => norm_num
              | succ n ih =>
                rw [Finset.sum_range_succ, ih]
                simp only [Nat.succ_eq_add_one]
                rw [show n+1+{k}+1 = (n+{k}+1)+1 by omega,
                  Nat.choose_succ_succ' (n+{k}+1) {k+1}]
                have hw := Nat.add_one_mul_choose_eq (n+{k}) {k}
                nlinarith only [hw]
            """,
        )
        task(
            "marked-vandermonde", v, {"second_pool": k},
            f"For all natural n,r, prove the natural-number identity "
            f"sum((i+1)*C(n+1,i+1)*C({k},j), over all natural pairs i+j=r) "
            f"= (n+1)*C(n+{k},r). There is no restriction on r; binomial coefficients "
            "outside their natural range are zero.",
            f"""
            forall n r : Nat,
              (Finset.Nat.antidiagonal r).sum (fun ij =>
                (ij.1+1)*Nat.choose (n+1) (ij.1+1)*Nat.choose {k} ij.2) =
                (n+1)*Nat.choose (n+{k}) r
            """,
            f"""
            by
              intro n r
              calc
                (Finset.Nat.antidiagonal r).sum (fun ij =>
                    (ij.1+1)*Nat.choose (n+1) (ij.1+1)*Nat.choose {k} ij.2) =
                    (n+1)*(Finset.Nat.antidiagonal r).sum (fun ij =>
                      Nat.choose n ij.1*Nat.choose {k} ij.2) := by
                  rw [Finset.mul_sum]
                  apply Finset.sum_congr rfl
                  intro ij hij
                  rw [Nat.mul_comm (ij.1+1) (Nat.choose (n+1) (ij.1+1)),
                    <- Nat.add_one_mul_choose_eq n ij.1]
                  ring
                _ = (n+1)*Nat.choose (n+{k}) r := by rw [<- Nat.add_choose_eq]
            """,
        )
        task(
            "colored-binomial-moment", v, {"colors": k},
            f"For every natural n, prove both sum(C(n,i)*{k}^i, 0<=i<=n) = {k+1}^n "
            f"and sum((i+1)*C(n+1,i+1)*{k}^i, 0<=i<=n) = (n+1)*{k+1}^n. "
            "All arithmetic is natural, and C denotes the binomial coefficient.",
            f"""
            forall n : Nat,
              (Finset.range (n+1)).sum (fun i => Nat.choose n i*{k}^i) = {k+1}^n @and
              (Finset.range (n+1)).sum (fun i =>
                (i+1)*Nat.choose (n+1) (i+1)*{k}^i) = (n+1)*{k+1}^n
            """,
            f"""
            by
              intro n
              have hb : (Finset.range (n+1)).sum (fun i => Nat.choose n i*{k}^i) = {k+1}^n := by
                simpa [mul_comm] using (add_pow ({k} : Nat) 1 n).symm
              constructor
              @dot exact hb
              @dot calc
                  (Finset.range (n+1)).sum (fun i =>
                      (i+1)*Nat.choose (n+1) (i+1)*{k}^i) =
                      (n+1)*(Finset.range (n+1)).sum (fun i => Nat.choose n i*{k}^i) := by
                    rw [Finset.mul_sum]
                    apply Finset.sum_congr rfl
                    intro i hi
                    rw [Nat.mul_comm (i+1) (Nat.choose (n+1) (i+1)),
                      <- Nat.add_one_mul_choose_eq n i]
                    ring
                  _ = (n+1)*{k+1}^n := by rw [hb]
            """,
        )


def analytic_inequalities() -> None:
    family(
        "cubic-tangent", "elementary-analytic",
        "A sharp tangent bound for the cubic",
        "Factor the tangent deficit as (x-a)^2*(x+2*a), then use strict positivity for equality.",
        "An elementary convexity-type estimate includes the exact contact point and the domain boundary.",
        "positive-factor-tangent-bound", ["sq_nonneg", "mul_nonneg", "mul_eq_zero"],
    )
    family(
        "quartic-jensen", "elementary-analytic",
        "A weighted quartic convexity inequality",
        "Prove two weighted quadratic inequalities and legitimately square the first using nonnegativity.",
        "This is a fourth-power convexity estimate for arbitrary signs, requiring two separate square deficits.",
        "iterated-quadratic-convexity", ["sq_nonneg", "mul_le_mul"],
    )
    family(
        "strict-cubic-monotonicity", "elementary-analytic",
        "Strict global monotonicity of a cubic perturbation",
        "Factor a two-point difference and prove its quadratic factor strictly positive via squares.",
        "A global strict comparison for all real pairs is required, not a derivative value at one point.",
        "positive-factor-monotonicity", ["sq_nonneg", "mul_pos", "sub_pos"],
    )
    family(
        "rational-monotonicity", "elementary-analytic",
        "Strict monotonicity beyond a reciprocal minimum",
        "Control both denominator signs, then factor the cross-multiplied difference.",
        "A rational function must be strictly increasing on the exact half-line including its minimum endpoint.",
        "reciprocal-quadratic-extrema",
        ["div_lt_div_iff\u2080", "mul_pos", "sub_pos"],
        ["Mathlib/Algebra/Order/Field/Basic.lean"],
    )
    for v, k in enumerate(range(2, 7), 1):
        task(
            "cubic-tangent", v, {"contact_point": k},
            f"For every nonnegative real x, prove {3*k*k}*x <= x^3+{2*k**3}. "
            f"Prove equality holds if and only if x={k}.",
            f"""
            forall x : Real, 0 <= x ->
              {3*k*k}*x <= x^3+{2*k**3} @and
              ({3*k*k}*x = x^3+{2*k**3} @iff x = {k})
            """,
            f"""
            by
              intro x hx
              have hf : 0 < x+{2*k} := by linarith only [hx]
              have hg := mul_nonneg (sq_nonneg (x-{k})) (le_of_lt hf)
              constructor
              @dot nlinarith only [hg]
              @dot constructor
                @dot intro he
                  have hp : (x-{k})*(x-{k})*(x+{2*k}) = 0 := by nlinarith only [he]
                  rcases mul_eq_zero.mp hp with hz | hz
                  @dot rcases mul_eq_zero.mp hz with h | h <;> linarith only [h]
                  @dot linarith only [hf, hz]
                @dot intro he
                  subst x
                  norm_num
            """,
        )
        task(
            "quartic-jensen", v, {"weight": k},
            f"For all real x,y, including negative values, prove "
            f"(x+{k}*y)^4 <= {(k+1)**3}*(x^4+{k}*y^4). "
            "The target is the complete weighted fourth-power convexity inequality.",
            f"""
            forall x y : Real, (x+{k}*y)^4 <= {(k+1)**3}*(x^4+{k}*y^4)
            """,
            f"""
            by
              intro x y
              have h1 : (x+{k}*y)^2 <= {k+1}*(x^2+{k}*y^2) := by
                nlinarith only [sq_nonneg (x-y)]
              have h2 : (x^2+{k}*y^2)^2 <= {k+1}*(x^4+{k}*y^4) := by
                nlinarith only [sq_nonneg (x^2-y^2)]
              have hn : (0 : Real) <= {k+1}*(x^2+{k}*y^2) := by positivity
              have h3 := mul_le_mul h1 h1 (sq_nonneg (x+{k}*y)) hn
              nlinarith only [h2, h3]
            """,
        )
        task(
            "strict-cubic-monotonicity", v, {"linear_coefficient": k},
            f"Prove that the real function f(x)=x^3+{k}*x is strictly increasing on the "
            f"whole real line: for every real x<y, x^3+{k}*x < y^3+{k}*y.",
            f"StrictMono (fun x : Real => x^3+{k}*x)",
            f"""
            by
              intro x y hxy
              have hq : 0 < x^2+x*y+y^2+{k} := by
                nlinarith only [sq_nonneg (x+y), sq_nonneg x, sq_nonneg y]
              have hp := mul_pos (sub_pos.mpr hxy) hq
              dsimp only
              nlinarith only [hp]
            """,
        )
        task(
            "rational-monotonicity", v, {"left_endpoint": k},
            f"For all real x,y with {k}<=x and x<y, prove "
            f"(x^2+{k*k})/x < (y^2+{k*k})/y. Thus the exact rational expression "
            f"is strictly increasing on [{k},infinity), including comparisons from x={k}.",
            f"""
            forall x y : Real, {k} <= x -> x < y ->
              (x^2+{k*k})/x < (y^2+{k*k})/y
            """,
            f"""
            by
              intro x y hx hxy
              have hx0 : 0 < x := by linarith only [hx]
              have hy0 : 0 < y := by linarith only [hx, hxy]
              have hp0 := mul_pos hx0 (sub_pos.mpr hxy)
              have hxx : ({k*k} : Real) <= x^2 := by
                nlinarith only [hx, sq_nonneg (x-{k})]
              have hprod : ({k*k} : Real) < x*y := by nlinarith only [hxx, hp0]
              have hp := mul_pos (sub_pos.mpr hxy) (sub_pos.mpr hprod)
              apply (div_lt_div_iff@zero hx0 hy0).2
              nlinarith only [hp]
            """,
        )


def generate() -> list[dict]:
    FAMILIES.clear()
    TASKS.clear()
    inequalities()
    recurrences()
    finite_sums()
    divisibility()
    combinatorics()
    analytic_inequalities()
    return sorted(TASKS, key=lambda record: record["id"])


def finite_sanity_checks() -> int:
    """Exact finite examples catch formula mistakes; these are not universal proofs."""
    checks = 0

    def check(condition: bool) -> None:
        nonlocal checks
        if not condition:
            raise AssertionError("Exact finite mathematical sanity check failed")
        checks += 1

    values = [Fraction(-3), Fraction(-1, 2), Fraction(0), Fraction(2, 3), Fraction(3)]
    choose = lambda n, r: comb(n, r) if 0 <= r <= n else 0
    for k in range(2, 7):
        for x in values:
            for y in values:
                s = x+y
                gap = (k+1)*(x*x+k*y*y)-k*s*s
                check(gap == (x-k*y)**2 and gap >= 0)
                check((gap == 0) == (x == k*y))
                check((x+k*y)**4 <= (k+1)**3*(x**4+k*y**4))
                for z in values:
                    c = 1+k*k+(k+1)**2
                    g = c*(x*x+y*y+z*z)-(x+k*y+(k+1)*z)**2
                    check(g >= 0 and ((g == 0) == (y == k*x and z == (k+1)*x)))
                    if min(x, y, z) >= 0:
                        check((x+y+z)*(x**k+y**k+z**k) <= 3*(x**(k+1)+y**(k+1)+z**(k+1)))
                for a in values:
                    for b in values:
                        g = (a*a+k*b*b)*(x*x+k*y*y)-(a*x+k*b*y)**2
                        check(g == k*(a*y-b*x)**2 and (g == 0) == (a*y == b*x))
                if x < y:
                    check(x**3+k*x < y**3+k*y)
            for c in values:
                vertex = -x/(2*k)
                check((k*vertex**2+x*vertex+c >= 0) == (x*x <= 4*k*c))
            if x >= 0:
                check(3*k*k*x <= x**3+2*k**3)
                check((3*k*k*x == x**3+2*k**3) == (x == k))
        for x in [Fraction(1, 2), Fraction(k), Fraction(k+2)]:
            check((x*x+k*k)/x >= 2*k and (((x*x+k*k)/x == 2*k) == (x == k)))
        for x in [Fraction(k), Fraction(k+1, 1)]:
            for d in [Fraction(1, 5), Fraction(1), Fraction(5)]:
                y = x+d
                check((x*x+k*k)/x < (y*y+k*k)/y)
        for a in values:
            affine = quadratic = alternating = repeated0 = a
            distinct0, distinct1 = Fraction(2), Fraction(k+1)
            repeated1 = k*(a+1)
            reciprocal = Fraction(1)
            for n in range(9):
                check(affine == (a+1)*k**n-1)
                check(quadratic == a+k*n*n+n)
                check(2*alternating == k+(2*a-k)*(-1)**n)
                check(k-(k-alternating) == alternating)
                check(distinct0 == k**n+1)
                check(repeated0 == (n+a)*k**n)
                check(reciprocal == Fraction(1, 1+k*n))
                affine = k*affine+k-1
                quadratic += 2*k*n+k+1
                alternating = k-alternating
                distinct0, distinct1 = distinct1, (k+1)*distinct1-k*distinct0
                repeated0, repeated1 = repeated1, 2*k*repeated1-k*k*repeated0
                reciprocal /= 1+k*reciprocal
        for n in range(13):
            check(6*sum((k*i+1)**2 for i in range(n)) == k*k*n*(n-1)*(2*n-1)+6*k*n*(n-1)+6*n)
            check(4*sum((i+k)**3 for i in range(n)) == (n+k)**2*(n+k-1)**2-k*k*(k-1)**2)
            check((k-1)**2*sum((i+1)*k**i for i in range(n)) == 1-(n+1)*k**n+n*k**(n+1))
            check(sum((Fraction(1, (i+k)*(i+k+1)) for i in range(n)), Fraction(0)) == Fraction(1, k)-Fraction(1, n+k))
            check(2*sum((-1)**i*(2*i+k) for i in range(n)) == k-1-(-1)**n*(2*n+k-1))
            check(6*sum(sum(k*j+1 for j in range(i)) for i in range(n)) == n*(n-1)*(k*(n-2)+3))
            check(((k+1)**n-1-n*k) % (k*k) == 0)
            check(((n+k)*(n+k+1)*(n+k+2)) % 6 == 0)
            base = 4*(k-1)+1
            check((pow(base, 2**n, 2**(n+2))-1) % 2**(n+2) == 0)
            check(sum(choose(i+k, k) for i in range(n)) == choose(n+k, k+1))
            check(sum((i+k+1)*choose(i+k, k) for i in range(n)) == (k+1)*choose(n+k+1, k+2))
            check(sum(choose(n, i)*k**i for i in range(n+1)) == (k+1)**n)
            check(sum((i+1)*choose(n+1, i+1)*k**i for i in range(n+1)) == (n+1)*(k+1)**n)
            for r in range(n+k+3):
                check(sum((i+1)*choose(n+1, i+1)*choose(k, r-i) for i in range(r+1)) == (n+1)*choose(n+k, r))
    for a, b in [(2, 1), (3, 2), (4, 3), (5, 2), (7, 3)]:
        for n in range(13):
            check((a**n-(-b)**n) % (a+b) == 0)
    return checks


def validate(records: list[dict]) -> dict:
    # Disable bytecode before importing the repository's read-only schema/policy.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT.parent))
    from leanbenchmark.domain import Task
    from leanbenchmark.verifier import validate_fragment

    assert len(records) == EXPECTED_COUNT
    assert len({record["id"] for record in records}) == EXPECTED_COUNT
    assert len({record["formal_statement"] for record in records}) == EXPECTED_COUNT
    counts = Counter(record["family"] for record in records)
    assert len(counts) == EXPECTED_FAMILIES
    assert set(counts.values()) == {VARIANTS}
    topics = Counter()
    for record in records:
        Task.model_validate(record)
        validate_fragment(record["formal_statement"])
        validate_fragment(record["reference_proof"], proof=True)
        assert record["status"] == "candidate"
        assert record["full_eligible"] is True
        assert record["imports"] == ["Mathlib"]
        assert record["origin"] == "original"
        assert record["source"]["license"] == "MIT"
        assert record["difficulty_review"]["actor"] == "AI curator"
        assert record["difficulty_review"]["empirical"] is False
        assert record["verification"]["live_proof_pass"] is None
        assert record["verification"]["state"] == "not_run"
        assert record["environment"] == {"lean_toolchain": LEAN, "mathlib_revision": MATHLIB}
        assert record["reference_proof"].startswith("by\n")
        assert record["formal_statement"].startswith(("forall ", "StrictMono "))
        assert not any(token in record["formal_statement"] + record["reference_proof"] for token in ["@", "{{", "}}"])
        assert record["shared_proof_structure"]["independent_instances"] is False
        assert f"family:{record['family']}" in record["tags"]
        assert f"shared-proof-structure:{record['family']}" in record["tags"]
        assert record["generator"] == GENERATOR
        topics[record["tags"][0]] += 1
    return {
        "total": len(records),
        "families": len(counts),
        "variants_per_family": VARIANTS,
        "family_counts": dict(sorted(counts.items())),
        "topic_counts": dict(sorted(topics.items())),
        "schema_and_fragment_policy": "passed",
        "exact_finite_sanity_checks": finite_sanity_checks(),
        "finite_checks_are_proofs": False,
        "live_lean_compilation": "not_run; main curator required before ready",
        "ready_count": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Parse and validate the existing 150 candidate JSON files; write nothing.")
    args = parser.parse_args()
    records = generate()
    validate(records)
    expected_paths = {OUT / f"{record['id']}.json" for record in records}
    existing_paths = set(OUT.glob("bench-*.json"))
    unexpected = existing_paths - expected_paths
    if unexpected:
        raise RuntimeError(f"Unowned/unexpected benchmark files; no deletion attempted: {sorted(unexpected)}")
    if not args.check_only:
        for record in records:
            path = OUT / f"{record['id']}.json"
            if path.exists():
                old = json.loads(path.read_text(encoding="utf-8"))
                if old != record:
                    raise RuntimeError(
                        f"Refusing to overwrite a changed or externally reviewed candidate: {path}. "
                        "Reconcile explicitly before regeneration."
                    )
        for record in records:
            path = OUT / f"{record['id']}.json"
            if not path.exists():
                path.write_text(json.dumps(record, ensure_ascii=True, indent=2)+"\n", encoding="ascii")
    if set(OUT.glob("bench-*.json")) != expected_paths:
        raise AssertionError("The on-disk benchmark file set is incomplete or contains unexpected files")
    parsed = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(expected_paths)]
    if parsed != records:
        raise AssertionError("On-disk candidates differ from the deterministic generator")
    report = validate(parsed)
    report["mode"] = "read-only-parse-verification" if args.check_only else "generate-and-parse-verify"
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
