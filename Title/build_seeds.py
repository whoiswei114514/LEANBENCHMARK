"""Build 220 original, provisionally calibrated reference-seed tasks.

This is deterministic template expansion, not independent AI problem generation.
Running it resets seed readiness to candidate. Run validate_corpus.py afterwards
to compile the exact statements and reference terms before promoting readiness.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ACCESSED_AT = "2026-09-14"
MATHLIB_COMMIT = "f897ebcf72cd16f89ab4577d0c826cd14afaafc7"
DIRECTORIES = {
    "low": "low",
    "medium": "medim",
    "high": "high",
    "xhigh": "xigh",
    "max": "max",
    "impossible": "Impossible",
}
SCOPE_SOURCES = {
    "low": (
        "Original elementary algebra and integer-arithmetic seeds; "
        "scope reference: Mathematics in Lean, Basics",
        "https://leanprover-community.github.io/mathematics_in_lean/C02_Basics.html",
        "Mathematics in Lean authors and contributors (scope reference only)",
    ),
    "medium": (
        "Original undergraduate foundation seeds; scope reference: "
        "MIT OpenCourseWare 18.01SC Single Variable Calculus",
        "https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/",
        "MIT OpenCourseWare course authors (scope reference only)",
    ),
    "high": (
        "Original analysis and algebra foundation seeds; scope reference: "
        "MIT OpenCourseWare 18.100A Real Analysis",
        "https://ocw.mit.edu/courses/18-100a-real-analysis-fall-2020/",
        "MIT OpenCourseWare course authors (scope reference only)",
    ),
}


def make_task(
    tier: str,
    family: str,
    variant: int,
    label: str,
    statement: str,
    formal: str,
    proof: str,
    topic: str,
) -> dict:
    title, url, attribution = SCOPE_SOURCES[tier]
    return {
        "id": f"seed-{tier}-{family}-{variant:02d}",
        "tier": tier,
        "title": f"{label} (parameter {variant + 1}; provisional seed)",
        "statement": statement,
        "formal_statement": formal,
        "reference_proof": proof,
        "imports": ["Mathlib"],
        "status": "candidate",
        "source": {
            "title": title,
            "url": url,
            "license": (
                "Original LEANBENCHMARK text and proof; see repository LICENSE. "
                "Linked curriculum/tutorial is not copied or relicensed."
            ),
            "attribution": (
                "Benchmark concept and tier aspirations: human requester. "
                "Original seed statements, reference terms, and generator: AI. "
                + attribution
                + ". No source exercise was copied."
            ),
            "accessed_at": ACCESSED_AT,
        },
        "tags": [
            topic,
            f"family:{tier}-{family}",
            f"variant:{variant:02d}",
            "parameterized-original",
            "calibration:provisional",
            "smoke-test",
            "not-independent-diversity",
            "lean:v4.24.0",
            f"mathlib:{MATHLIB_COMMIT}",
        ],
        "readiness_notes": (
            "Formal statement is a closed Prop and is the immutable target; "
            "the prose is an original description of that target. "
            "Candidate until the exact reference term is compiled and its axioms "
            "are checked on Lean/mathlib v4.24.0. "
            "Tier is an aspirational topic bucket, NOT validated Gaokao, "
            "undergraduate, or postgraduate-exam difficulty. Some tasks are "
            "intentionally easy infrastructure smoke tests. Parameter variants "
            "within a family share proof structure and must remain in one split."
        ),
        "origin": "seed",
        "lean_project": "mathlib",
    }


def low(k: int) -> list[tuple[str, str, str, str, str]]:
    return [
        (
            "Additive lower bound",
            f"For every natural number n, n + {k} is at least n.",
            f"forall n : Nat, n <= n + {k}",
            "by\n  intro n\n  omega",
            "integer-order",
        ),
        (
            "Discarding a positive offset",
            f"If natural numbers n and m satisfy n + {k} <= m, prove n <= m.",
            f"forall n m : Nat, n + {k} <= m -> n <= m",
            "by\n  intro n m h\n  omega",
            "integer-order",
        ),
        (
            "Discrete upper bound",
            f"If a natural number n is smaller than {k}, prove n + 1 <= {k}.",
            f"forall n : Nat, n < {k} -> n + 1 <= {k}",
            "by\n  intro n h\n  omega",
            "integer-order",
        ),
        (
            "Integer distributive identity",
            f"For every integer x, prove {k}*x + {k} = {k}*(x + 1).",
            f"forall x : Int, {k} * x + {k} = {k} * (x + 1)",
            "by\n  intro x\n  ring",
            "polynomial-identity",
        ),
        (
            "Shifted square expansion",
            f"For real x, expand (x + {k})^2 as x^2 + {2*k}*x + {k*k}.",
            f"forall x : Real, (x + {k}) ^ 2 = x ^ 2 + {2*k} * x + {k*k}",
            "by\n  intro x\n  ring",
            "polynomial-identity",
        ),
        (
            "Scaled difference of squares",
            f"For real x and y, prove (x + {k}*y)*(x - {k}*y) = x^2 - {k*k}*y^2.",
            f"forall x y : Real, (x + {k} * y) * (x - {k} * y) = x ^ 2 - {k*k} * y ^ 2",
            "by\n  intro x y\n  ring",
            "polynomial-identity",
        ),
        (
            "Quadratic nonnegativity",
            f"For real x, prove x^2 - {2*k}*x + {k*k} >= 0 by completing the square.",
            f"forall x : Real, 0 <= x ^ 2 - {2*k} * x + {k*k}",
            f"by\n  intro x\n  nlinarith [sq_nonneg (x - {k})]",
            "real-inequality",
        ),
        (
            "Fixed-sum square bound",
            f"If real x and y have sum {k}, prove x^2 + y^2 >= {k*k}/2.",
            f"forall x y : Real, x + y = {k} -> ({k*k} : Real) / 2 <= x ^ 2 + y ^ 2",
            "by\n  intro x y h\n  nlinarith [sq_nonneg (x - y)]",
            "real-inequality",
        ),
        (
            "Remainder of an affine integer",
            f"For every integer n, prove ({k}*n + {k+1}) modulo {k} equals 1.",
            f"forall n : Int, ({k} * n + {k+1}) % {k} = 1",
            "by\n  intro n\n  omega",
            "congruence",
        ),
        (
            "Squared roots of a factored quadratic",
            f"If real x satisfies (x - {k})*(x + {k}) = 0, prove x^2 = {k*k}.",
            f"forall x : Real, (x - {k}) * (x + {k}) = 0 -> x ^ 2 = {k*k}",
            "by\n  intro x h\n  nlinarith",
            "quadratic-equation",
        ),
    ]


def medium(k: int) -> list[tuple[str, str, str, str, str]]:
    return [
        (
            "Two-coordinate weighted square bound",
            f"For real x,y, prove (x + {k}*y)^2 <= {1+k*k}*(x^2+y^2).",
            f"forall x y : Real, (x + {k} * y) ^ 2 <= {1+k*k} * (x ^ 2 + y ^ 2)",
            f"by\n  intro x y\n  nlinarith [sq_nonneg ({k} * x - y)]",
            "cauchy-schwarz",
        ),
        (
            "Scaled quadratic minimum",
            f"For every real x, prove {k}*x^2 - {2*k*(k+1)}*x + {k*(k+1)**2} >= 0.",
            f"forall x : Real, 0 <= {k} * x ^ 2 - {2*k*(k+1)} * x + {k*(k+1)**2}",
            f"by\n  intro x\n  nlinarith [sq_nonneg (x - {k+1})]",
            "quadratic-optimization",
        ),
        (
            "Difference of cubes factorization",
            f"For real x, factor x^3 - {k**3} as (x - {k})*(x^2 + {k}*x + {k*k}).",
            f"forall x : Real, x ^ 3 - {k**3} = (x - {k}) * (x ^ 2 + {k} * x + {k*k})",
            "by\n  intro x\n  ring",
            "polynomial-factorization",
        ),
        (
            "Arithmetic progression by induction",
            f"For n natural, twice the sum of {k}*(i+1)+{k+1} over 0 <= i < n "
            f"is {k}*n*(n+1)+{2*(k+1)}*n.",
            f"forall n : Nat, 2 * (Finset.sum (Finset.range n) "
            f"(fun i : Nat => {k} * (i + 1) + {k+1})) = "
            f"{k} * n * (n + 1) + {2*(k+1)} * n",
            "by\n  intro n\n  induction n with\n"
            "  | zero => norm_num\n"
            "  | succ n ih =>\n"
            "    rw [Finset.sum_range_succ]\n"
            "    simp only [Nat.succ_eq_add_one]\n"
            "    nlinarith [ih]",
            "finite-sum-induction",
        ),
        (
            "Derivative of a monomial",
            f"For real x, show t -> t^{k} has derivative {k}*x^{k-1} at x.",
            f"forall x : Real, HasDerivAt (fun t : Real => t ^ {k}) ({k} * x ^ {k-1}) x",
            f"by\n  intro x\n  simpa using (hasDerivAt_id x).pow {k}",
            "differentiation",
        ),
        (
            "Continuity of a polynomial",
            f"Prove the real function x -> x^{k} + {k}*x + 1 is continuous.",
            f"Continuous (fun x : Real => x ^ {k} + {k} * x + 1)",
            "by\n  fun_prop",
            "continuity",
        ),
        (
            "Injectivity of a nonconstant affine map",
            f"Prove x -> {k}*x + {k+2} is injective on the real numbers.",
            f"Function.Injective (fun x : Real => {k} * x + {k+2})",
            "by\n  intro x y h\n  dsimp at h\n  nlinarith",
            "injectivity",
        ),
        (
            "Recovering a square sum from symmetric data",
            f"If real x,y satisfy x+y={k+3} and x*y={k+1}, "
            f"prove x^2+y^2={(k+3)**2-2*(k+1)}.",
            f"forall x y : Real, x + y = {k+3} -> x * y = {k+1} -> "
            f"x ^ 2 + y ^ 2 = {(k+3)**2-2*(k+1)}",
            "by\n  intro x y hs hp\n  nlinarith",
            "symmetric-polynomials",
        ),
        (
            "Divisibility of an integer linear combination",
            f"If {k} divides integers a and b, prove {k} divides {k+2}*a+b.",
            f"forall a b : Int, Dvd.dvd ({k} : Int) a -> Dvd.dvd ({k} : Int) b -> "
            f"Dvd.dvd ({k} : Int) ({k+2} * a + b)",
            "by\n  intro a b ha hb\n"
            "  rcases ha with " + "\u27e8u, hu\u27e9" + "\n"
            "  rcases hb with " + "\u27e8v, hv\u27e9" + "\n"
            f"  refine " + "\u27e8" + f"{k+2} * u + v, ?_" + "\u27e9" + "\n"
            "  rw [hu, hv]\n  ring",
            "integer-divisibility",
        ),
        (
            "Triangle inequality with a scaled summand",
            f"For real x,y, prove |x+{k}*y| <= |x|+|{k}*y|.",
            f"forall x y : Real, |x + {k} * y| <= |x| + |{k} * y|",
            "by\n  intro x y\n  exact abs_add _ _",
            "absolute-value",
        ),
    ]


def high(k: int) -> list[tuple[str, str, str, str, str]]:
    return [
        (
            "Quartic sum-of-squares inequality",
            f"For real x,y, prove {4*k}*x^2*y^2 <= (x^2+{k}*y^2)^2.",
            f"forall x y : Real, {4*k} * x ^ 2 * y ^ 2 <= (x ^ 2 + {k} * y ^ 2) ^ 2",
            f"by\n  intro x y\n  nlinarith [sq_nonneg (x ^ 2 - {k} * y ^ 2)]",
            "sum-of-squares",
        ),
        (
            "Three-coordinate weighted square bound",
            f"For real x,y,z, prove (x+{k}*y+{k+1}*z)^2 "
            f"<= {1+k*k+(k+1)**2}*(x^2+y^2+z^2).",
            f"forall x y z : Real, (x + {k} * y + {k+1} * z) ^ 2 <= "
            f"{1+k*k+(k+1)**2} * (x ^ 2 + y ^ 2 + z ^ 2)",
            "by\n  intro x y z\n"
            f"  nlinarith [sq_nonneg ({k} * x - y), sq_nonneg ({k+1} * x - z), "
            f"sq_nonneg ({k+1} * y - {k} * z)]",
            "cauchy-schwarz",
        ),
        (
            "Cubic telescoping sum with real casts",
            f"For natural n, sum ((i+1+{k})^3-(i+{k})^3) over 0 <= i < n "
            f"in the reals to get (n+{k})^3-{k**3}.",
            f"forall n : Nat, (Finset.sum (Finset.range n) "
            f"(fun i : Nat => ((i : Real) + 1 + {k}) ^ 3 - ((i : Real) + {k}) ^ 3)) "
            f"= ((n : Real) + {k}) ^ 3 - {k**3}",
            "by\n  intro n\n  induction n with\n"
            "  | zero => norm_num\n"
            "  | succ n ih =>\n"
            "    simp only [Finset.sum_range_succ, Nat.succ_eq_add_one, "
            "Nat.cast_add, Nat.cast_one]\n"
            "    rw [ih]\n"
            "    ring",
            "finite-sum-induction",
        ),
        (
            "Derivative after an affine substitution",
            f"For real x, show t -> (t+{k})^{k+2} "
            f"has derivative {k+2}*(x+{k})^{k+1} at x.",
            f"forall x : Real, HasDerivAt (fun t : Real => (t + {k}) ^ {k+2}) "
            f"({k+2} * (x + {k}) ^ {k+1}) x",
            f"by\n  intro x\n  simpa using ((hasDerivAt_id x).add_const {k}).pow {k+2}",
            "chain-rule",
        ),
        (
            "Multiplicativity of a finite real determinant",
            f"For any real {k} by {k} matrices A and B, prove det(A*B)=det(A)*det(B).",
            f"forall A B : Matrix (Fin {k}) (Fin {k}) Real, "
            "Matrix.det (A * B) = Matrix.det A * Matrix.det B",
            "by\n  intro A B\n  exact Matrix.det_mul A B",
            "linear-algebra-library-retrieval",
        ),
        (
            "Determinant of a transpose",
            f"For any real {k} by {k} matrix A, prove det(transpose A)=det(A).",
            f"forall A : Matrix (Fin {k}) (Fin {k}) Real, "
            "Matrix.det (Matrix.transpose A) = Matrix.det A",
            "by\n  intro A\n  exact Matrix.det_transpose A",
            "linear-algebra-library-retrieval",
        ),
        (
            "Powers commute with conjugation",
            f"For permutations a,b of a {k}-element set, prove "
            f"(a*b*a^(-1))^{k}=a*b^{k}*a^(-1).",
            f"forall a b : Equiv.Perm (Fin {k}), "
            f"(a * b * a ^ (-1 : Int)) ^ {k} = a * b ^ {k} * a ^ (-1 : Int)",
            "by\n  intro a b\n  group",
            "group-theory",
        ),
        (
            "Injectivity under composition on a finite type",
            f"For injective maps f,g on a {k}-element set, prove f composed with g is injective.",
            f"forall f g : Fin {k} -> Fin {k}, Function.Injective f -> "
            "Function.Injective g -> Function.Injective (fun x => f (g x))",
            "by\n  intro f g hf hg\n  exact hf.comp hg",
            "functions-library-retrieval",
        ),
        (
            "Canceling a factor in a nonzero power",
            f"For a nonzero real x, prove x^{k}/x=x^{k-1}.",
            f"forall x : Real, Not (x = 0) -> x ^ {k} / x = x ^ {k-1}",
            "by\n  intro x hx\n  field_simp [hx]\n  <;> ring",
            "field-identities",
        ),
        (
            "A polynomial limit via continuity",
            f"Show x^{k}+{k}*x tends to {k**k+k*k} as real x tends to {k}.",
            f"Filter.Tendsto (fun x : Real => x ^ {k} + {k} * x) "
            f"(nhds ({k} : Real)) (nhds (({k} : Real) ^ {k} + {k} * {k}))",
            "by\n"
            f"  have h : Continuous (fun x : Real => x ^ {k} + {k} * x) := by fun_prop\n"
            f"  exact h.tendsto {k}",
            "limits",
        ),
    ]


def main() -> None:
    for directory in DIRECTORIES.values():
        (ROOT / directory).mkdir(exist_ok=True)
    total = 0
    for tier, variants, factory in [
        ("low", 10, low),
        ("medium", 6, medium),
        ("high", 6, high),
    ]:
        for variant in range(1, variants + 1):
            families = factory(variant + 1)
            assert len(families) == 10
            for number, (label, text, formal, proof, topic) in enumerate(families, 1):
                record = make_task(
                    tier, f"f{number:02d}", variant, label, text, formal, proof, topic
                )
                path = ROOT / DIRECTORIES[tier] / (record["id"] + ".json")
                if path.exists():
                    existing = json.loads(path.read_text(encoding="utf-8"))
                    if existing.get("origin") != "seed":
                        raise RuntimeError(f"Refusing to overwrite non-seed record: {path}")
                path.write_text(
                    json.dumps(record, ensure_ascii=True, indent=2) + "\n",
                    encoding="utf-8",
                )
                total += 1
    print(f"Generated {total} candidate seeds across 30 parameterized families.")
    print("Calibration is provisional. No Lean readiness claim has been made.")


if __name__ == "__main__":
    main()
