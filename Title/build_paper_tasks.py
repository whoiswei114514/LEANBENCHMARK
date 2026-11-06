"""Build the paper-backed XHIGH corpus, without running a model or claiming proof passes.

Only writes Title/xigh/paper-*/ and docs/PAPER_CATALOGUE.md.  PDFs are
downloaded from the listed primary hosts; public manifests never embed paper text.
Run with the repository virtualenv (httpx and pypdf are already dependencies).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
REV = "0df444a360eaa60ab8c11dca51a86af692955474"
LEAN = "v4.33.1"
ACCESSED = "2026-09-17"
RAW = f"https://raw.githubusercontent.com/leanprover-community/mathlib4/{REV}/"
GITHUB = f"https://github.com/leanprover-community/mathlib4/blob/{REV}/"
PRIVATE = (
    "Copyright retained by the authors/publisher. Publicly accessible primary-host "
    "copy; no redistribution permission inferred. PDF is a local, private research "
    "input, not covered by the repository MIT license. Publish the link/hash manifest only."
)
ARXIV = (
    "Author-submitted arXiv preprint; no blanket redistribution permission inferred. "
    "Keep the downloaded PDF private and publish its link/hash manifest only."
)


@dataclass(frozen=True)
class Paper:
    title: str
    authors: tuple[str, ...]
    year: int
    url: str
    publication: str
    license: str = PRIVATE
    extraction: str = "PDF text; inspect formulas against the page image when necessary"


PAPERS = {
    "alon1999": Paper(
        "Combinatorial Nullstellensatz",
        ("Noga Alon",), 1999,
        "https://web.math.princeton.edu/~nalon/PDFS/null2.pdf",
        "Combinatorics, Probability and Computing 8, 7-29; author manuscript, 26 PDF pages",
    ),
    "egz1961": Paper(
        "Theorem in the additive number theory",
        ("Paul Erdos", "Abraham Ginzburg", "Abraham Ziv"), 1961,
        "https://www.renyi.hu/~p_erdos/1961-25.pdf",
        "Bulletin of the Research Council of Israel 10F; institutional two-page reprint",
    ),
    "erdos1932": Paper(
        "Beweis eines Satzes von Tschebyschef",
        ("Paul Erdos",), 1932,
        "https://www.renyi.hu/~p_erdos/1932-01.pdf",
        "Acta Scientiarum Mathematicarum (Szeged) 5, 194-198",
        extraction="German article with imperfect OCR; opening and conclusion checked on the original",
    ),
    "petridis2011": Paper(
        "New Proofs of Plunnecke-type Estimates for Product Sets in Groups",
        ("Giorgis Petridis",), 2011,
        "https://arxiv.org/pdf/1101.3507",
        "arXiv:1101.3507v3, 24 June 2011; Mathematika 58 (2012), 31-44",
        ARXIV,
    ),
    "tao2008": Paper(
        "Product set estimates for non-commutative groups",
        ("Terence Tao",), 2008,
        "https://arxiv.org/pdf/math/0601431",
        "Combinatorica 28, 547-594; arXiv:math/0601431v3, 26 October 2011",
        ARXIV,
    ),
    "dillies-mehta2022": Paper(
        "Formalising Szemeredi's Regularity Lemma in Lean",
        ("Yael Dillies", "Bhavik Mehta"), 2022,
        "https://drops.dagstuhl.de/storage/00lipics/lipics-vol237-itp2022/"
        "LIPIcs.ITP.2022.9/LIPIcs.ITP.2022.9.pdf",
        "ITP 2022, LIPIcs 237, 9:1-9:19; DOI 10.4230/LIPIcs.ITP.2022.9",
        "CC-BY-4.0, as stated on PDF page 1. Attribution: Yael Dillies and Bhavik Mehta.",
    ),
    "ahlswede-daykin1978": Paper(
        "An Inequality for the Weights of Two Families of Sets, Their Unions and Intersections",
        ("Rudolf Ahlswede", "David E. Daykin"), 1978,
        "https://www.math.uni-bielefeld.de/ahlswede/homepage/public/30.pdf",
        "Z. Wahrscheinlichkeitstheorie verw. Gebiete 43, 183-185",
    ),
    "ahlswede-daykin1979": Paper(
        "Inequalities for a Pair of Maps S x S to S with S a Finite Set",
        ("Rudolf Ahlswede", "David E. Daykin"), 1979,
        "https://www.math.uni-bielefeld.de/ahlswede/homepage/public/33.pdf",
        "Mathematische Zeitschrift 165, 267-289",
    ),
    "ahlswede-zhang1990": Paper(
        "An Identity in Combinatorial Extremal Theory",
        ("Rudolf Ahlswede", "Zhen Zhang"), 1990,
        "https://www.math.uni-bielefeld.de/ahlswede/homepage/public/65.pdf",
        "Advances in Mathematics 80, 137-151",
        extraction=(
            "Image-only scan: all 15 pages require rendering/OCR, not empty-text acceptance. "
            "Claim locators on printed pp. 137-139 checked visually."
        ),
    ),
    "gusakov-mehta-miller2021": Paper(
        "Formalizing Hall's Marriage Theorem in Lean",
        ("Alena Gusakov", "Bhavik Mehta", "Kyle A. Miller"), 2021,
        "https://arxiv.org/pdf/2101.00127",
        "arXiv:2101.00127v1, 1 January 2021",
        ARXIV,
    ),
}


@dataclass(frozen=True)
class Claim:
    key: str
    title: str
    papers: tuple[str, ...]
    family: str
    locator: str
    statement: str
    formal: str
    proof: str
    mathlib_path: str
    declarations: tuple[str, ...]
    rationale: str
    scope: str = "Complete stated claim, with all quantifiers and hypotheses retained."


CLAIMS: list[Claim] = []


def add(key, title, papers, locator, statement, formal, proof, path, declarations,
        rationale, *, family=None, scope=None):
    CLAIMS.append(Claim(
        key, title, tuple(papers), family or papers[0], locator, statement,
        dedent(formal).strip(), dedent(proof).strip(), "Mathlib/" + path,
        tuple(declarations), rationale,
        scope or "Complete stated claim, with all quantifiers and hypotheses retained.",
    ))


add(
    "alon-nullstellensatz-ideal", "Combinatorial Nullstellensatz: degree-controlled ideal representation",
    ["alon1999"], "Theorem 1.1, manuscript p. 1; proof pp. 2-3, including the subring assertion",
    "For a polynomial over an integral domain that vanishes on a finite nonempty Cartesian "
    "grid, construct a linear combination of the univariate grid-vanishing polynomials. "
    "Each summand must have total degree at most the original polynomial. Arbitrary finite "
    "variable types and arbitrary nonempty coordinate sets are included.",
    """
    forall (R I : Type) [CommRing R] [IsDomain R] [Finite I]
      (S : I -> Finset R), (forall i, (S i).Nonempty) ->
      forall f : MvPolynomial I R,
      (forall x : I -> R, (forall i, x i \u2208 S i) -> MvPolynomial.eval x f = 0) ->
      exists h : Finsupp I (MvPolynomial I R),
        (forall i, ((S i).prod (fun s => MvPolynomial.X i - MvPolynomial.C s) * h i).totalDegree
          <= f.totalDegree) \u2227
        f = Finsupp.linearCombination (MvPolynomial I R)
          (fun i => (S i).prod (fun s => MvPolynomial.X i - MvPolynomial.C s)) h
    """,
    """
    by
      intro R I instR instDomain instFinite S hS f hf
      exact MvPolynomial.combinatorial_nullstellensatz_exists_linearCombination S hS f hf
    """,
    "Combinatorics/Nullstellensatz.lean",
    ["MvPolynomial.combinatorial_nullstellensatz_exists_linearCombination"],
    "Multivariate grid vanishing, ideal membership, and simultaneous total-degree control.",
    scope="Integral-domain formulation of the field/subring theorem; no degree bound is dropped.",
)
add(
    "alon-nullstellensatz-nonvanishing", "Combinatorial Nullstellensatz: nonvanishing on a grid",
    ["alon1999"], "Theorem 1.2, manuscript p. 2; proof p. 3",
    "A multivariate polynomial with a nonzero coefficient at a monomial of total degree "
    "equal to its total degree cannot vanish on every point of a Cartesian grid whose "
    "ith coordinate set has more than the ith exponent elements. Produce the point.",
    """
    forall (F I : Type) [Field F] [Finite I] (f : MvPolynomial I F)
      (t : Finsupp I Nat), f.coeff t \u2260 0 -> f.totalDegree = t.degree ->
      forall S : I -> Finset F, (forall i, t i < (S i).card) ->
      exists x : I -> F, (forall i, x i \u2208 S i) \u2227 MvPolynomial.eval x f \u2260 0
    """,
    """
    by
      intro F I instF instFinite f t ht hdeg S hS
      exact MvPolynomial.combinatorial_nullstellensatz_exists_eval_nonzero f t ht hdeg S hS
    """,
    "Combinatorics/Nullstellensatz.lean",
    ["MvPolynomial.combinatorial_nullstellensatz_exists_eval_nonzero"],
    "The coefficient criterion and existential grid witness, not a one-variable root bound.",
)
add(
    "alon-chevalley-warning", "Chevalley-Warning: a second common zero over every prime field",
    ["alon1999"], "Theorem 3.1 and its proof, manuscript p. 4",
    "Over F_p, a finite system of polynomials whose total degrees sum to less than "
    "the number of variables cannot have exactly one common zero. Given a common zero, "
    "produce a different common zero. Both the number of variables and equations vary.",
    """
    forall (p : Nat) [Fact p.Prime] (n m : Nat)
      (f : Fin m -> MvPolynomial (Fin n) (ZMod p)),
      Finset.univ.sum (fun i => (f i).totalDegree) < n ->
      forall c : Fin n -> ZMod p,
      (forall i, MvPolynomial.eval c (f i) = 0) ->
      exists x : Fin n -> ZMod p, (forall i, MvPolynomial.eval x (f i) = 0) \u2227 x \u2260 c
    """,
    """
    by
      classical
      intro p instPrime n m f hdeg c hc
      let Z := {x : Fin n -> ZMod p // forall i, MvPolynomial.eval x (f i) = 0}
      let z : Z := \u27e8c, hc\u27e9
      have hd : p \u2223 Fintype.card Z :=
        char_dvd_card_solutions_of_fintype_sum_lt p (by simpa using hdeg)
      have hz : 0 < Fintype.card Z := @Fintype.card_pos Z _ \u27e8z\u27e9
      have hp : p.Prime := Fact.out
      obtain \u27e8x, hx\u27e9 := Fintype.exists_ne_of_one_lt_card (hp.one_lt.trans_le (Nat.le_of_dvd hz hd)) z
      exact \u27e8x.val, x.property, fun h => hx (Subtype.ext h)\u27e9
    """,
    "FieldTheory/ChevalleyWarning.lean",
    ["char_dvd_card_solutions_of_fintype_sum_lt"],
    "A complete polynomial-system theorem; the reference uses root-count divisibility to build a new root.",
    scope="Exactly Alon's prime-field Theorem 3.1, not a claim to its unstated general finite-field extension.",
)
add(
    "alon-cauchy-davenport", "Cauchy-Davenport with the sharp prime-modulus cutoff",
    ["alon1999"], "Theorem 3.2, manuscript pp. 4-5",
    "For every prime p and nonempty subsets A and B of Z/pZ, prove "
    "|A+B| >= min(p, |A|+|B|-1). The saturating case at p is included.",
    """
    forall (p : Nat), p.Prime -> forall A B : Finset (ZMod p),
      A.Nonempty -> B.Nonempty ->
      min p (A.card + B.card - 1) <= (Finset.image\u2082 (fun a b => a + b) A B).card
    """,
    """
    by
      intro p hp A B hA hB
      exact ZMod.cauchy_davenport hp hA hB
    """,
    "Combinatorics/Additive/CauchyDavenport.lean", ["ZMod.cauchy_davenport"],
    "Full sharp sumset theorem over an arbitrary prime field; not only the unsaturated case.",
)
add(
    "erdos-ginzburg-ziv", "Erdos-Ginzburg-Ziv for all positive moduli and repeated entries",
    ["egz1961", "alon1999"], "1961 paper: opening theorem and both pages of proof; "
    "Alon manuscript p. 17 distinguishes the full theorem from prime-only Proposition 8.2",
    "For any positive integer n, every multiset of at least 2n-1 integers contains "
    "exactly n entries whose sum is divisible by n. Multiplicities and composite moduli matter.",
    """
    forall n : Nat, 0 < n -> forall s : Multiset Int, 2 * n - 1 <= s.card ->
      exists t : Multiset Int, t <= s \u2227 t.card = n \u2227 (n : Int) \u2223 t.sum
    """,
    """
    by
      intro n hn s hs
      exact Int.erdos_ginzburg_ziv_multiset s hs
    """,
    "Combinatorics/Additive/ErdosGinzburgZiv.lean", ["Int.erdos_ginzburg_ziv_multiset"],
    "Composite-modulus zero-sum selection with exact size; the original induction is essential.",
    family="erdos-ginzburg-ziv1961",
    scope="Complete existence theorem. This is not a separate prime-case quota entry.",
)
add(
    "petridis-minimal-growth", "Petridis's minimal-growth triple-product inequality",
    ["petridis2011"], "Proposition 2.1, pp. 5-6",
    "Let A be a nonempty finite subset of an arbitrary group, with minimal "
    "right-growth by B among its subsets. For every finite C prove "
    "|CAB| |A| <= |AB| |CA|. Minimal growth is written with cleared denominators.",
    """
    forall (G : Type) [Group G] [DecidableEq G],
      letI : Monoid (Finset G) := Finset.monoid
      forall A B C : Finset G, A.Nonempty ->
      (forall A' : Finset G, A' \u2286 A -> (A * B).card * A'.card <= (A' * B).card * A.card) ->
      (C * A * B).card * A.card <= (A * B).card * (C * A).card
    """,
    """
    by
      intro G instGroup instDec
      letI : Monoid (Finset G) := Finset.monoid
      dsimp only
      intro A B C hA h
      exact Finset.pluennecke_petridis_inequality_mul C h
    """,
    "Combinatorics/Additive/PluenneckeRuzsa.lean", ["Finset.pluennecke_petridis_inequality_mul"],
    "The paper's central noncommutative minimal-growth proposition, uniformly for all translating sets.",
)
add(
    "petridis-pluennecke-ruzsa", "Plunnecke-Ruzsa: all iterated sum-and-difference sets",
    ["petridis2011"], "Theorem 1.2, p. 2, proved in Section 3, pp. 7-8",
    "In any abelian group, for nonempty finite A and arbitrary finite B, bound "
    "|B^m (B^n)^(-1)| by (|AB|/|A|)^(m+n) |A| for all natural m,n. "
    "Multiplicative notation represents the paper's additive kB-lB; powers are repeated "
    "set products, not pointwise scalar images. The rational ratio is exact.",
    """
    forall (G : Type) [CommGroup G] [DecidableEq G],
      letI : DivisionCommMonoid (Finset G) := Finset.divisionCommMonoid
      forall A B : Finset G, A.Nonempty -> forall m n : Nat,
      ((B ^ m / B ^ n).card : NNRat) <=
        ((A * B).card / A.card : NNRat) ^ (m + n) * A.card
    """,
    """
    by
      intro G instGroup instDec
      letI : DivisionCommMonoid (Finset G) := Finset.divisionCommMonoid
      dsimp only
      intro A B hA m n
      exact Finset.pluennecke_ruzsa_inequality_pow_div_pow_mul hA B m n
    """,
    "Combinatorics/Additive/PluenneckeRuzsa.lean",
    ["Finset.pluennecke_ruzsa_inequality_pow_div_pow_mul"],
    "Sharp arbitrary-order growth bound, not merely doubling, tripling, or a fixed exponent.",
    scope="Equivalent multiplicative notation; additionally includes the harmless m+n <= 1 boundary cases.",
)
add(
    "tao-ruzsa-triangle", "Noncommutative Ruzsa triangle inequality",
    ["tao2008", "petridis2011"], "Tao Lemma 3.2, p. 5, displayed measure inequality and "
    "Example 2.3, p. 4; Petridis Lemma 4.2, p. 8",
    "For finite subsets A,B,C of any group, prove |AC^(-1)| |B| <= "
    "|AB^(-1)| |CB^(-1)|. This is the discrete cardinality form of the triangle "
    "inequality, valid without commutativity.",
    """
    forall (G : Type) [Group G] [DecidableEq G],
      letI : Div (Finset G) := Finset.div
      forall A B C : Finset G, (A / C).card * B.card <= (A / B).card * (C / B).card
    """,
    """
    by
      intro G instGroup instDec
      letI : Div (Finset G) := Finset.div
      dsimp only
      intro A B C
      exact Finset.ruzsa_triangle_inequality_div_div_div A B C
    """,
    "Combinatorics/Additive/PluenneckeRuzsa.lean", ["Finset.ruzsa_triangle_inequality_div_div_div"],
    "Three arbitrary finite subsets in a noncommutative group; a substantive counting inequality.",
    scope="Complete discrete triangle inequality, not the paper's full Haar-measure framework. "
    "Inversion equates |CB^(-1)| with |BC^(-1)|; empty sets are included.",
)
add(
    "tao-ruzsa-covering", "Ruzsa covering by a bounded number of difference-set translates",
    ["tao2008", "petridis2011"], "Tao Lemma 3.6, p. 7, second orientation; "
    "Petridis Lemma 4.1, p. 8",
    "If B is a nonempty finite group subset and |AB| <= K|B|, construct F contained "
    "in A with |F| <= K and A contained in F(BB^(-1)). The witness, size, and covering "
    "requirements are all part of the conclusion.",
    """
    forall (G : Type) [Group G] [DecidableEq G],
      letI : DivisionMonoid (Finset G) := Finset.divisionMonoid
      forall (A B : Finset G) (K : Real), B.Nonempty -> ((A * B).card : Real) <= K * B.card ->
      exists F : Finset G, F \u2286 A \u2227 (F.card : Real) <= K \u2227 A \u2286 F * (B / B)
    """,
    """
    by
      intro G instGroup instDec
      letI : DivisionMonoid (Finset G) := Finset.divisionMonoid
      dsimp only
      intro A B K hB hK
      exact Finset.ruzsa_covering_mul hB hK
    """,
    "Combinatorics/Additive/RuzsaCovering.lean", ["Finset.ruzsa_covering_mul"],
    "Constructive small-doubling covering lemma; exact multiplicative order matters.",
    scope="Complete discrete second orientation of Lemma 3.6, using counting measure (Example 2.3).",
)
add(
    "tao-signed-product-growth", "Small tripling controls arbitrary higher signed products",
    ["tao2008"], "Lemma 3.4 and its induction, p. 6, in the discrete setting of Example 2.3",
    "For a finite subset A of any group with |A^3| <= K|A|, every ordered product "
    "of m >= 3 factors, each either A or A^(-1), has size at most "
    "K^(3(m-2)) |A|. All sign patterns and all lengths at least three are quantified.",
    """
    forall (G : Type) [Group G] [DecidableEq G],
      letI : DivisionMonoid (Finset G) := Finset.divisionMonoid
      forall (A : Finset G) (K : Real) (m : Nat), 3 <= m ->
      ((A ^ (3 : Nat)).card : Real) <= K * A.card ->
      forall e : Fin m -> Int, (forall i, |e i| = 1) ->
      (((List.finRange m).map (fun i => A ^ e i)).prod.card : Real)
        <= K ^ (3 * (m - 2)) * A.card
    """,
    """
    by
      intro G instGroup instDec
      letI : DivisionMonoid (Finset G) := Finset.divisionMonoid
      dsimp only
      intro A K m hm hA e he
      exact Finset.small_alternating_pow_of_small_tripling hm hA e he
    """,
    "Combinatorics/Additive/SmallTripling.lean", ["Finset.small_alternating_pow_of_small_tripling"],
    "Unbounded product length and every inverse/sign pattern; noncommutative growth theorem.",
    scope="Explicit higher-product (m >= 3) form of the paper's K^O_m(1) result. "
    "The exponent 3(m-2) comes from pinned mathlib, not a numerical claim printed in Tao. "
    "Lengths 1 and 2 and the continuous version are not asserted as this target.",
)
add(
    "dillies-mehta-regularity", "Equitable Szemeredi regularity with a graph-independent bound",
    ["dillies-mehta2022"], "Theorem 1, p. 9:3; effective formal statement, Section 3.5, p. 9:10",
    "For every positive epsilon and minimum number l of parts, find M independently "
    "of the graph. Every finite simple graph with at least l vertices has an epsilon-uniform "
    "equipartition with between l and M parts. Equitability is required, not discarded.",
    """
    forall e : Real, 0 < e -> forall l : Nat, exists M : Nat,
      forall (V : Type) [Fintype V] [DecidableEq V] (G : SimpleGraph V) [DecidableRel G.Adj],
      l <= Fintype.card V ->
      exists P : Finpartition (Finset.univ : Finset V),
        P.IsEquipartition \u2227 l <= P.parts.card \u2227 P.parts.card <= M \u2227 P.IsUniform G e
    """,
    """
    by
      intro e he l
      refine \u27e8SzemerediRegularity.bound e l, ?_\u27e9
      intro V instFin instDec G instAdj hl
      exact szemeredi_regularity G he hl
    """,
    "Combinatorics/SimpleGraph/Regularity/Lemma.lean", ["szemeredi_regularity"],
    "Full equitable regularity theorem with graph-independent quantifier order and both part bounds.",
)
add(
    "dillies-mehta-triangle-counting", "Triangle counting for three dense uniform vertex classes",
    ["dillies-mehta2022"], "Lemma 3, p. 9:5; triangle_counting2, Section 4, p. 9:11",
    "For three pairwise disjoint vertex sets X,Y,Z of a finite graph, if every pair "
    "is epsilon-uniform and has density at least 2 epsilon, prove there are at least "
    "(1-2 epsilon) epsilon^3 |X||Y||Z| triangles. Assume 0 < epsilon <= 1/2.",
    """
    forall (V : Type) [Fintype V] [DecidableEq V] (G : SimpleGraph V) [DecidableRel G.Adj]
      (X Y Z : Finset V) (e : Real), 0 < e -> e <= 1 / 2 ->
      2 * e <= G.edgeDensity X Y -> G.IsUniform e X Y -> Disjoint X Y ->
      2 * e <= G.edgeDensity X Z -> G.IsUniform e X Z -> Disjoint X Z ->
      2 * e <= G.edgeDensity Y Z -> G.IsUniform e Y Z -> Disjoint Y Z ->
      (1 - 2 * e) * e ^ 3 * X.card * Y.card * Z.card <= ((G.cliqueFinset 3).card : Real)
    """,
    """
    by
      intro V instFin instDec G instAdj X Y Z e he hhalf dXY uXY hXY dXZ uXZ hXZ dYZ uYZ hYZ
      exact G.triangle_counting dXY uXY hXY dXZ uXZ hXZ dYZ uYZ hYZ
    """,
    "Combinatorics/SimpleGraph/Triangle/Counting.lean", ["SimpleGraph.triangle_counting"],
    "Quantitative regularity-to-triangle-count result with all three uniformity and disjointness conditions.",
)
add(
    "dillies-mehta-triangle-removal", "Triangle removal with a uniform positive density threshold",
    ["dillies-mehta2022"], "Theorem 2, p. 9:4; Section 4, triangle_removal, p. 9:13",
    "For each 0 < epsilon <= 1 find positive delta, independent of the finite graph. "
    "A graph with fewer than delta times the cube of its vertex count triangles "
    "can be made triangle-free by deleting fewer than epsilon times the square "
    "of its vertex count edges.",
    """
    forall e : Real, 0 < e -> e <= 1 -> exists d : Real, 0 < d \u2227
      forall (V : Type) [Fintype V] [DecidableEq V] (G : SimpleGraph V) [DecidableRel G.Adj],
      ((G.cliqueFinset 3).card : Real) < d * (Fintype.card V : Real) ^ 3 ->
      exists H <= G, exists _ : DecidableRel H.Adj,
        ((G.edgeFinset.card : Real) - H.edgeFinset.card) < e * (Fintype.card V ^ 2 : Nat)
          \u2227 H.CliqueFree 3
    """,
    """
    by
      intro e he h1
      refine \u27e8SimpleGraph.triangleRemovalBound e, SimpleGraph.triangleRemovalBound_pos he, ?_\u27e9
      intro V instFin instDec G instAdj hG
      exact SimpleGraph.triangle_removal hG
    """,
    "Combinatorics/SimpleGraph/Triangle/Removal.lean",
    ["SimpleGraph.triangle_removal", "SimpleGraph.triangleRemovalBound_pos"],
    "Uniform epsilon-delta removal theorem, including the actual triangle-free subgraph witness.",
)
add(
    "dillies-mehta-roth", "Qualitative Roth theorem for dense subsets of integer intervals",
    ["dillies-mehta2022"], "Theorem 4, p. 9:5; Section 5, roth, p. 9:15",
    "Every positive density has a threshold N such that every subset A of {0,...,n-1}, "
    "n >= N, of size at least density*n contains a nontrivial three-term arithmetic "
    "progression. ThreeAPFree is mathlib's predicate excluding such progressions; "
    "its negation is the entire conclusion, not just a repeated-point progression.",
    """
    forall d : Real, 0 < d -> exists N : Nat, forall n : Nat, N <= n ->
      forall A : Finset Nat, A \u2286 Finset.range n -> d * n <= (A.card : Real) ->
      \u00ac ThreeAPFree (A : Set Nat)
    """,
    """
    by
      intro d hd
      refine \u27e8cornersTheoremBound (d / 3), ?_\u27e9
      intro n hn A hA hsize
      exact roth_3ap_theorem_nat d hd hn A hA hsize
    """,
    "Combinatorics/Additive/Corner/Roth.lean", ["roth_3ap_theorem_nat"],
    "Full qualitative density theorem with a uniform threshold and a nontrivial progression.",
    scope="Zero-based interval is a translation of the paper's one-based interval. "
    "No quantitative logarithmic Roth bound is claimed.",
)
add(
    "ahlswede-zhang-identity", "Ahlswede-Zhang exact identity for arbitrary set families",
    ["ahlswede-zhang1990"], "Theorem 1, printed p. 138; definitions (1.1)-(1.2), p. 137",
    "For a nonempty family F of nonempty subsets of a finite nonempty ground set of size n, "
    "sum |intersection of the members of F contained in X|/(|X| choose(n,|X|)) over all X. "
    "Use zero for X containing no family member and at the empty X. Prove the sum is "
    "exactly one. AhlswedeZhang.infSum expands to this rational sum.",
    """
    forall (A : Type) [Fintype A] [DecidableEq A] [Nonempty A] (F : Finset (Finset A)),
      F.Nonempty -> (\u2205 : Finset A) \u2209 F -> AhlswedeZhang.infSum F = 1
    """,
    """
    by
      intro A instFin instDec instNonempty F hF h0
      exact AhlswedeZhang.infSum_eq_one hF h0
    """,
    "Combinatorics/SetFamily/AhlswedeZhang.lean", ["AhlswedeZhang.infSum_eq_one"],
    "Exact identity with the nonzero correction terms, not the weaker antichain LYM bound.",
    scope="Nonempty family is explicit; the identity would be false for an empty family. "
    "The truncated intersection implements the paper's empty-incidence convention.",
)
add(
    "ahlswede-zhang-lym", "LYM weighted antichain inequality",
    ["ahlswede-zhang1990"], "Proof of Theorem 1, printed p. 138, displayed reciprocal-binomial sum; "
    "equivalent layer form (2.1), p. 139",
    "For every antichain F in the Boolean lattice of an arbitrary finite ground set "
    "of size n, the sum of 1/choose(n,|S|) over S in F is at most one. "
    "All ranks are allowed; this is not just a single uniform layer.",
    """
    forall (A : Type) [Fintype A] (F : Finset (Finset A)),
      IsAntichain (fun s t : Finset A => s \u2286 t) (F : Set (Finset A)) ->
      F.sum (fun s => ((Fintype.card A).choose s.card : Rat)\u207b\u00b9) <= 1
    """,
    """
    by
      intro A instFin F hF
      exact Finset.lubell_yamamoto_meshalkin_inequality_sum_inv_choose hF
    """,
    "Combinatorics/SetFamily/LYM.lean",
    ["Finset.lubell_yamamoto_meshalkin_inequality_sum_inv_choose"],
    "Complete rank-weighted antichain inequality, strictly more information than a cardinality bound.",
    scope="The empty family and the antichain consisting of the empty set are also handled.",
)
add(
    "ahlswede-zhang-sperner", "Sperner's extremal antichain bound",
    ["ahlswede-zhang1990"], "Section 2, equation (2.2), printed p. 139, specialization c(i)=1; "
    "Sperner/LYM chain count on p. 138",
    "An antichain of subsets of an arbitrary n-element set has at most choose(n,floor(n/2)) "
    "members. This is the full extremal bound, with no fixed dimension or fixed rank restriction.",
    """
    forall (A : Type) [Fintype A] (F : Finset (Finset A)),
      IsAntichain (fun s t : Finset A => s \u2286 t) (F : Set (Finset A)) ->
      F.card <= (Fintype.card A).choose (Fintype.card A / 2)
    """,
    """
    by
      intro A instFin F hF
      exact hF.sperner
    """,
    "Combinatorics/SetFamily/LYM.lean", ["IsAntichain.sperner"],
    "Extremal set-family theorem for all finite sizes; related to LYM but a separately identified claim.",
    scope="Explicit standard corollary of (2.2), not a claim to formalize the paper's uniqueness results. "
    "Shares the antichain/LYM lineage; do not describe the three AZ tasks as independent discoveries.",
)
add(
    "ahlswede-daykin-four-functions", "Ahlswede-Daykin four-functions inequality on distributive lattices",
    ["ahlswede-daykin1978", "ahlswede-daykin1979"],
    "1978 Theorem 1 and its distributive-lattice corollary, p. 183; "
    "1979 Section 9, (9.1)-(9.2), p. 286",
    "Let four nonnegative real functions on a distributive lattice satisfy the pointwise "
    "meet-join product inequality. For any two finite subfamilies, prove the corresponding "
    "product-of-sums inequality over those families and their pairwise meets and joins.",
    """
    forall (L : Type) [DistribLattice L] [DecidableEq L] (a b c d : L -> Real),
      (forall x, 0 <= a x) -> (forall x, 0 <= b x) ->
      (forall x, 0 <= c x) -> (forall x, 0 <= d x) ->
      (forall x y, a x * b y <= c (x \u2293 y) * d (x \u2294 y)) ->
      forall S T : Finset L,
      S.sum a * T.sum b <=
        (Finset.image\u2082 (fun x y : L => x \u2293 y) S T).sum c *
        (Finset.image\u2082 (fun x y : L => x \u2294 y) S T).sum d
    """,
    """
    by
      intro L instL instDec a b c d ha hb hc hd h S T
      exact four_functions_theorem a b c d ha hb hc hd h S T
    """,
    "Combinatorics/SetFamily/FourFunctions.lean", ["four_functions_theorem"],
    "Full weighted four-functions theorem, arbitrary finite subfamilies and distributive lattices.",
    family="ahlswede-daykin1978-1979",
)
add(
    "ahlswede-daykin-cardinality", "Daykin's meet-join cardinality inequality",
    ["ahlswede-daykin1979", "ahlswede-daykin1978"],
    "1979 Section 9.I, (9.3), p. 287; 1978 distributive-lattice corollary",
    "For arbitrary finite families S,T in a distributive lattice, prove |S||T| <= "
    "|{s meet t}| |{s join t}|. No chain or Boolean-lattice-only hypothesis is imposed.",
    """
    forall (L : Type) [DistribLattice L] [DecidableEq L] (S T : Finset L),
      S.card * T.card <=
        (Finset.image\u2082 (fun x y : L => x \u2293 y) S T).card *
        (Finset.image\u2082 (fun x y : L => x \u2294 y) S T).card
    """,
    """
    by
      intro L instL instDec S T
      exact Finset.le_card_infs_mul_card_sups S T
    """,
    "Combinatorics/SetFamily/FourFunctions.lean", ["Finset.le_card_infs_mul_card_sups"],
    "A separately displayed research inequality; its relationship to four-functions is disclosed.",
    family="ahlswede-daykin1978-1979",
    scope="Complete inequality (9.3), a unit-weight specialization of four-functions. "
    "Not counted as a separate paper family or an independent proof technique.",
)
add(
    "ahlswede-daykin-marica-schoenheim", "Marica-Schoenheim difference-family inequality",
    ["ahlswede-daykin1979", "ahlswede-daykin1978"],
    "1979 Section 9.I(a), equation (9.4) and its proof, p. 287",
    "For any finite family F of finite sets, show that the family of all set differences "
    "S minus T with S,T in F has at least as many members as F.",
    """
    forall (A : Type) [DecidableEq A] (F : Finset (Finset A)),
      F.card <= (Finset.image\u2082 (fun s t : Finset A => s \\ t) F F).card
    """,
    """
    by
      intro A instDec F
      exact Finset.card_le_card_diffs F
    """,
    "Combinatorics/SetFamily/FourFunctions.lean", ["Finset.card_le_card_diffs"],
    "Full difference-family extremal inequality, not a numerical example or a fixed-size check.",
    family="ahlswede-daykin1978-1979",
)
add(
    "ahlswede-daykin-harris-kleitman", "Harris-Kleitman anticorrelation of increasing and decreasing families",
    ["ahlswede-daykin1979", "ahlswede-daykin1978"],
    "1979 Section 9.I(c), equation (9.6), p. 287, on the Boolean lattice",
    "For an increasing family U and a decreasing family D of subsets of an n-element "
    "set, prove 2^n |U intersection D| <= |U||D|. Both closure assumptions are explicit.",
    """
    forall (A : Type) [Fintype A] [DecidableEq A] (U D : Finset (Finset A)),
      IsUpperSet (U : Set (Finset A)) -> IsLowerSet (D : Set (Finset A)) ->
      2 ^ Fintype.card A * (U \u2229 D).card <= U.card * D.card
    """,
    """
    by
      intro A instFin instDec U D hU hD
      exact hU.card_inter_le_finset hD
    """,
    "Combinatorics/SetFamily/HarrisKleitman.lean", ["IsUpperSet.card_inter_le_finset"],
    "General Boolean-family correlation theorem; not a monotonicity or inclusion tautology.",
    family="ahlswede-daykin1978-1979",
    scope="Full Boolean-lattice Harris-Kleitman inequality, not the wider general-lattice claim in (9.6).",
)
add(
    "ahlswede-daykin-correlations", "Holley's comparison inequality for equal-mass lattice weights",
    ["ahlswede-daykin1979", "ahlswede-daykin1978"],
    "1979 Section 9.III, (9.10)-(9.12), p. 288; equal-total-mass normalization",
    "For nonnegative weights f,g of equal total mass on a finite distributive lattice, "
    "assume f(a)g(b) <= f(a meet b)g(a join b). Every nonnegative increasing observable "
    "has f-weighted sum at most its g-weighted sum. Zero mass is included.",
    """
    forall (L : Type) [DistribLattice L] [Fintype L] (f g w : L -> Real),
      (forall x, 0 <= f x) -> (forall x, 0 <= g x) -> (forall x, 0 <= w x) ->
      Monotone w -> Finset.univ.sum f = Finset.univ.sum g ->
      (forall a b, f a * g b <= f (a \u2293 b) * g (a \u2294 b)) ->
      Finset.univ.sum (fun x => w x * f x) <= Finset.univ.sum (fun x => w x * g x)
    """,
    """
    by
      intro L instL instFin f g w hf hg hw hmono hmass h
      exact holley f g w hw hf hg hmono hmass h
    """,
    "Combinatorics/SetFamily/FourFunctions.lean", ["holley"],
    "Full stochastic comparison for arbitrary monotone observables, not just one chosen event.",
    family="ahlswede-daykin1978-1979",
    scope="Equal-mass form of (9.12); nonzero weights can be normalized to this form. "
    "Meet/join orientation is swapped by naming f=beta, g=alpha.",
)
add(
    "ahlswede-daykin-fkg", "FKG positive correlation for log-supermodular lattice weights",
    ["ahlswede-daykin1979", "ahlswede-daykin1978"],
    "1979 Section 9.IV, equations (9.13)-(9.14), pp. 288-289",
    "On a finite distributive lattice with nonnegative log-supermodular weight mu, "
    "any two nonnegative increasing real functions are positively correlated. "
    "Retain the total-mass factor, so weights need not be probability-normalized.",
    """
    forall (L : Type) [DistribLattice L] [Fintype L] (f g mu : L -> Real),
      (forall x, 0 <= mu x) -> (forall x, 0 <= f x) -> (forall x, 0 <= g x) ->
      Monotone f -> Monotone g ->
      (forall a b, mu a * mu b <= mu (a \u2293 b) * mu (a \u2294 b)) ->
      Finset.univ.sum (fun x => mu x * f x) * Finset.univ.sum (fun x => mu x * g x)
        <= Finset.univ.sum mu * Finset.univ.sum (fun x => mu x * (f x * g x))
    """,
    """
    by
      intro L instL instFin f g mu hmu hf hg hfm hgm h
      exact fkg f g mu hmu hf hg hfm hgm h
    """,
    "Combinatorics/SetFamily/FourFunctions.lean", ["fkg"],
    "Full finite weighted FKG correlation inequality; not just uniform measure or indicator functions.",
    family="ahlswede-daykin1978-1979",
)
add(
    "erdos-bertrand", "Bertrand's postulate for every positive integer",
    ["erdos1932"], "Opening paragraph, p. 194; Sections 4-5, pp. 197-198, "
    "including the finite-small-n bridge",
    "For every positive natural n, find a prime p with n < p <= 2n. "
    "For n > 1 this is the usual strict interval; n=1 has witness p=2. "
    "The target includes small n, not merely the paper's large-n estimate.",
    """
    forall n : Nat, 0 < n ->
      exists p : Nat, Nat.Prime p \u2227 n < p \u2227 p <= 2 * n
    """,
    """
    by
      intro n hn
      exact Nat.exists_prime_lt_and_le_two_mul n (Nat.ne_of_gt hn)
    """,
    "NumberTheory/Bertrand.lean", ["Nat.exists_prime_lt_and_le_two_mul"],
    "Complete elementary research-paper proof target across all n, not its asymptotic core alone.",
)
add(
    "gusakov-mehta-miller-hall", "Finite Hall theorem: necessary and sufficient transversal condition",
    ["gusakov-mehta-miller2021"], "Theorem 2.1.3, p. 3; Section 3.1, pp. 5-6",
    "An arbitrary finite indexed family of finite sets has an injective choice of "
    "representatives exactly when every subfamily has union size at least its index size. "
    "Prove both directions and produce the injective function in the existence direction.",
    """
    forall (I A : Type) [Finite I] [DecidableEq A] (S : I -> Finset A),
      (forall J : Finset I, J.card <= (J.biUnion S).card) \u2194
        exists f : I -> A, Function.Injective f \u2227 forall i, f i \u2208 S i
    """,
    """
    by
      intro I A instFinite instDec S
      exact Finset.all_card_le_biUnion_card_iff_existsInjective' S
    """,
    "Combinatorics/Hall/Finite.lean", ["Finset.all_card_le_biUnion_card_iff_existsInjective'"],
    "Full transversal equivalence. Mathematical difficulty is below some regularity targets; "
    "research-formalization provenance alone is not empirical calibration.",
)
add(
    "gusakov-mehta-miller-infinite-hall", "Infinite Hall theorem for arbitrary index cardinality",
    ["gusakov-mehta-miller2021"], "Theorem 2.1.4 and compactness proof sketch, p. 3; "
    "Section 3.4, pp. 11-13, discusses the authors' countable formalization",
    "For an arbitrary, possibly uncountable, indexed family of finite sets, prove that "
    "an injective choice function exists exactly when every finite subfamily satisfies "
    "Hall's union-cardinality condition. There is no finiteness or countability assumption "
    "on the index type.",
    """
    forall (I A : Type) [DecidableEq A] (S : I -> Finset A),
      (forall J : Finset I, J.card <= (J.biUnion S).card) \u2194
        exists f : I -> A, Function.Injective f \u2227 forall i, f i \u2208 S i
    """,
    """
    by
      intro I A instDec S
      exact Finset.all_card_le_biUnion_card_iff_exists_injective S
    """,
    "Combinatorics/Hall/Basic.lean", ["Finset.all_card_le_biUnion_card_iff_exists_injective"],
    "Infinitary compactness plus finite matching. This is not a second notation for the finite theorem.",
    scope="The full arbitrary-cardinality theorem stated in the paper, using the newer pinned "
    "mathlib proof. Do not claim the 2021 authors themselves formalized the uncountable case.",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + "\n", encoding="ascii")


def fetch(url: str) -> bytes:
    import httpx

    # TLS verification stays enabled; httpx uses its CA bundle on Windows.
    last = None
    for attempt in range(3):
        try:
            response = httpx.get(url, follow_redirects=True, timeout=90)
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as exc:
            last = exc
            if attempt < 2:
                time.sleep(attempt + 1)
    raise RuntimeError(f"Could not fetch primary source {url}: {last}")


def check_pdf(data: bytes, url: str) -> int:
    import io
    from pypdf import PdfReader

    if not data.startswith(b"%PDF-"):
        raise ValueError(f"Not a PDF from {url}")
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted or not reader.pages:
        raise ValueError(f"Unreadable/encrypted PDF from {url}")
    return len(reader.pages)


def check_definitions() -> None:
    if len(CLAIMS) < 24 or len({c.key for c in CLAIMS}) != len(CLAIMS):
        raise ValueError("Need at least 24 unique claims")
    for c in CLAIMS:
        if not re.fullmatch(r"[a-z0-9-]+", c.key):
            raise ValueError(c.key)
        if not c.formal.startswith("forall ") or not c.proof.startswith("by\n"):
            raise ValueError(f"Incomplete target/reference: {c.key}")
        if re.search(r"\b(sorry|admit|axiom|native_decide)\b", c.formal + "\n" + c.proof):
            raise ValueError(f"Untrusted reference: {c.key}")
        if not c.papers or any(p not in PAPERS for p in c.papers):
            raise ValueError(f"Unknown paper: {c.key}")


def build(*, offline: bool, verify_symbols: bool) -> None:
    cache: dict[str, bytes] = {}
    # Reuse identical bytes already downloaded in any owned folder. This also
    # supports offline rebuilds without treating an arbitrary local PDF as provenance.
    for path in sorted((ROOT / "xigh").glob("paper-*/sources.json")):
        manifest = json.loads(path.read_text(encoding="ascii"))
        for item in manifest["source_files"]:
            local = path.parent / item["path"]
            if local.is_file():
                data = local.read_bytes()
                if sha256(data) == item["sha256"]:
                    cache[item["url"]] = data
    records = []
    source_code: dict[str, str] = {}
    for c in CLAIMS:
        folder = ROOT / "xigh" / ("paper-" + c.key)
        folder.mkdir(parents=True, exist_ok=True)
        source_files = []
        for i, paper_id in enumerate(c.papers):
            p = PAPERS[paper_id]
            relative = f"papers/{chr(97 + i)}.pdf"
            dest = folder / relative
            if p.url not in cache:
                if offline:
                    raise FileNotFoundError(f"Offline build needs verified manifest/bytes for {p.url}")
                cache[p.url] = fetch(p.url)
            data = cache[p.url]
            pages = check_pdf(data, p.url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists() or sha256(dest.read_bytes()) != sha256(data):
                dest.write_bytes(data)
            source_files.append({
                "path": relative, "url": p.url, "sha256": sha256(data), "license": p.license,
                "paper_id": paper_id, "title": p.title, "authors": list(p.authors),
                "published": str(p.year), "publication": p.publication,
                "bytes": len(data), "pages": pages, "accessed_at": ACCESSED,
                "extraction_notes": p.extraction,
                "redistribution": "CC-BY-4.0" if p.license.startswith("CC-BY") else "private-input-only",
            })
        if verify_symbols:
            code = source_code.setdefault(c.mathlib_path, "")
            if not code:
                code = fetch(RAW + c.mathlib_path).decode("utf-8")
                source_code[c.mathlib_path] = code
            for declaration in c.declarations:
                name = declaration.rsplit(".", 1)[-1]
                if not re.search(r"\b(?:theorem|lemma)\s+(?:_root_\.)?(?:\w+\.)*"
                                 + re.escape(name) + r"(?![\w'])", code):
                    raise ValueError(f"Missing declaration {declaration} in {c.mathlib_path}")
        primary = PAPERS[c.papers[0]]
        record = {
            "id": "paper-" + c.key, "tier": "xhigh", "title": c.title,
            "statement": c.statement, "formal_statement": c.formal, "reference_proof": c.proof,
            "imports": ["Mathlib"], "status": "candidate", "full_eligible": True,
            "source": {
                "title": primary.title, "url": primary.url,
                "primary_paper_urls": [PAPERS[p].url for p in c.papers],
                "authors": list(primary.authors), "published": str(primary.year),
                "publication": primary.publication, "locator": c.locator,
                "claim_scope": c.scope,
                "license": "Original task summary/wrapper: repository MIT. Mathlib: Apache-2.0. "
                           "Paper rights are separate; see each source_files entry.",
                "attribution": "Research authors listed per source; mathlib contributors; "
                               "original benchmark paraphrase and wrapper by AI curator.",
                "accessed_at": ACCESSED, "paper_family": c.family,
                "references": [{"title": "Pinned mathlib declaration source",
                                "url": GITHUB + c.mathlib_path}],
                "raw_url": RAW + c.mathlib_path, "declarations": list(c.declarations),
                "verification_method": "Primary paper claim inspected; pinned declaration signature "
                                       "inspected. This is not a kernel-verification receipt.",
            },
            "source_files": source_files,
            "difficulty_review": {
                "actor": "AI curator", "empirical": False, "tier": "xhigh",
                "verdict": "provisional-paper-scope-admission",
                "rationale": c.rationale,
                "calibration": "Not measured. Research provenance is not evidence of solver difficulty.",
                "proof_regime": "library-assisted",
                "whole_theorem_retrieval_allowed": True,
                "reference_shortcut_disclosed": True,
                "paper_family": c.family,
                "reviewed_at": ACCESSED,
            },
            "tags": ["paper-backed", "research-paper", "calibration:provisional",
                     "proof-regime:library-assisted", "reference-shortcut:disclosed",
                     "paperfamily:" + c.family],
            "baseline": {"lean": LEAN, "mathlib_commit": REV, "external_dependencies": [],
                         "execution": "not-run", "axiom_audit": "not-run"},
            "formalization_status": "closed-target-and-reference-await-pinned-compilation",
            "readiness_notes": "Full-eligible means nominated for the full-run quota, not ready/passed. "
                               "Requires pinned kernel elaboration, allowlisted-axiom audit and "
                               "independent admission review. Read every source file in this folder; "
                               "do not silently truncate or accept an image-only PDF as empty text.",
            "origin": "curated", "lean_project": "mathlib",
        }
        write_json(folder / "task.json", record)
        write_json(folder / "sources.json", {
            "schema": "paper-source-manifest-v1", "task_id": record["id"],
            "paper_family": c.family, "claim_locator": c.locator, "claim_scope": c.scope,
            "source_files": source_files,
            "copyright_policy": "The manifest and original summary are public. Do not commit "
                                "private-input-only PDFs or extracted paper text.",
            "folder_reading_policy": "Read every listed file completely. Image-only pages require "
                                     "OCR or image rendering. A text-extraction failure is not an empty paper.",
        })
        (folder / "README.md").write_text(
            f"# {c.title}\n\n{c.statement}\n\n"
            f"Claim locator: {c.locator}\n\nScope: {c.scope}\n\n"
            f"Paper family: `{c.family}`. This task is correlated with other tasks carrying that tag.\n\n"
            "Read `sources.json` and every complete file listed there. Only the original summary "
            "and the manifests may be published without checking each paper's license. "
            "Image-only scans must be rendered/OCR'd, never treated as empty context.\n\n"
            f"Target: Lean `{LEAN}`, mathlib `{REV}`, `import Mathlib` only. "
            "The `by` reference is library-assisted. Neither compilation nor a model run "
            "is claimed by this folder.\n",
            encoding="ascii",
        )
        records.append(record)
    write_catalogue(records)
    print(f"Built {len(records)} nonempty closed-target candidates from {len(cache)} primary PDFs; "
          "no readiness promotion, model run, or kernel-pass claim.")


def write_catalogue(records: list[dict]) -> None:
    families = {r["source"]["paper_family"] for r in records}
    lines = [
        "# Paper-Based XHIGH Catalogue", "",
        f"Curated {ACCESSED}. {len(records)} closed-target, nonempty-reference candidates; "
        f"{len(families)} paper families; full-run XHIGH quota: 20.", "",
        f"Required baseline: Lean `{LEAN}`, mathlib `{REV}`, only `import Mathlib`.", "",
        "## Admission Is Not Verification", "",
        "Every record is `status: candidate`, `full_eligible: true`. Eligibility is a nomination "
        "for the full run, not a claim of compilation, axiom clearance, independent review, or "
        "empirically demonstrated XHIGH difficulty. `difficulty_review.actor` is `AI curator`; "
        "`empirical` is false. Main must compile and audit references before promoting readiness. "
        "No user-requested model run was initiated by this builder.", "",
        "Proofs deliberately permit library-assisted retrieval, including reuse of a full theorem. "
        "Paper-level mathematical scope must not be confused with difficulty under unrestricted "
        "Mathlib retrieval. Hall and unweighted consequences may be easier than the regularity "
        "targets; this is disclosed, not measured away.", "",
        "## Scope And Dependence", "",
        "Different claims from one research paper have precise theorem/equation locators. "
        "They share `paperfamily:` tags and are correlated. Finite/infinite Hall differ by the "
        "unrestricted index cardinality, not notation. Nullstellensatz representation and "
        "nonvanishing are separately stated Theorems 1.1 and 1.2. Daykin and Sperner are "
        "explicitly disclosed specializations; no claim of 26 independent papers is made.", "",
        "No empty cap-set, sunflower, or Huang target is used. The six legacy flat XHIGH files "
        "are untouched and are not included in this catalogue's count. Erdos-Szekeres is not "
        "included because the identified Archive declaration is not supplied by `import Mathlib`.", "",
        "## Folder Contract", "",
        "Each `Title/xigh/paper-*/` has `task.json`, `sources.json`, an original `README.md`, "
        "and complete downloaded PDFs under `papers/`. `source_files` records the primary URL, "
        "SHA-256 of actual bytes, license, page count and byte count. Multi-paper folders contain "
        "every listed paper, not abstracts or clipped pages. The main folder reader must read "
        "all of them and must report truncation/extraction failures.", "",
        "**Scan warning:** Ahlswede-Zhang's 15-page institutional PDF is image-only. The "
        "claims on printed pp. 137-139 were visually inspected. Render/OCR every page for a "
        "full source-context run; empty `pypdf` output is not successful source ingestion.", "",
        "Most primary PDFs retain copyright and are local private inputs. Main must ignore "
        "nonredistributable PDFs and OCR text in git; this task does not edit the shared "
        "root `.gitignore`. Always retain public `sources.json` link/hash manifests. "
        "The Dillies-Mehta paper explicitly carries CC-BY-4.0. No lengthy copied paper text "
        "is put into public task summaries.", "",
        "## Rebuild And Check", "",
        "```powershell",
        ".\\.venv\\Scripts\\python.exe Title\\build_paper_tasks.py --verify-symbols",
        ".\\.venv\\Scripts\\python.exe Title\\build_paper_tasks.py --check",
        ".\\.venv\\Scripts\\python.exe Title\\build_paper_tasks.py --offline",
        "```", "",
        "The builder uses verified HTTPS with bounded retries, checks PDF headers/page counts, "
        "and reuses matching URL/hash bytes across folders. Offline mode needs existing "
        "manifests and their matching files. `--verify-symbols` checks declaration presence "
        "at the pinned revision; it does not compile Lean. `--check` validates records, hashes, "
        "and the repository's fragment policy without writing or calling a solver. Rebuilding "
        "restores candidate metadata; do not run it over separately curated/promoted records "
        "without reconciling those edits first.", "",
        "## Tasks", "",
        "| Task Folder | Family | Claim Locator | Pinned Declaration |",
        "| --- | --- | --- | --- |",
    ]
    for c in CLAIMS:
        lines.append(
            f"| `paper-{c.key}` | `{c.family}` | {c.locator} | "
            + ", ".join(f"`{d}`" for d in c.declarations) + " |"
        )
    lines += ["", "## Primary Papers", ""]
    for key, p in PAPERS.items():
        lines += [
            f"### {key}", "",
            f"{', '.join(p.authors)}. *{p.title}*. {p.publication}.",
            f"Primary full-paper URL: {p.url}", "",
            f"Rights: {p.license}", "",
        ]
    lines += [
        "## Verification Ledger", "",
        "Builder creation and static/hash checks are separate from mathematical verification. "
        "The JSON baseline starts with `execution: not-run` and `axiom_audit: not-run`. "
        "Only actual runner receipts may establish passes. No Docker image is built here.", "",
    ]
    (REPO / "docs" / "PAPER_CATALOGUE.md").write_text("\n".join(lines), encoding="ascii")


def check_records() -> None:
    sys.path.insert(0, str(REPO))
    from leanbenchmark.domain import Task
    from leanbenchmark.verifier import make_source

    for c in CLAIMS:
        folder = ROOT / "xigh" / ("paper-" + c.key)
        r = json.loads((folder / "task.json").read_text(encoding="ascii"))
        Task.model_validate(r)
        make_source(r["formal_statement"], r["reference_proof"])
        if r["id"] != "paper-" + c.key or r["tier"] != "xhigh" or not r["full_eligible"]:
            raise ValueError(f"Wrong task identity/admission: {c.key}")
        if r["imports"] != ["Mathlib"] or r["difficulty_review"]["empirical"] is not False:
            raise ValueError(f"Wrong import/review metadata: {c.key}")
        if r["baseline"]["lean"] != LEAN or r["baseline"]["mathlib_commit"] != REV:
            raise ValueError(f"Wrong baseline: {c.key}")
        m = json.loads((folder / "sources.json").read_text(encoding="ascii"))
        if m["source_files"] != r["source_files"]:
            raise ValueError(f"Manifest mismatch: {c.key}")
        for source in r["source_files"]:
            path = (folder / source["path"]).resolve()
            if not path.is_relative_to((folder / "papers").resolve()):
                raise ValueError(f"Escaping source path: {path}")
            data = path.read_bytes()
            if sha256(data) != source["sha256"] or len(data) != source["bytes"]:
                raise ValueError(f"Changed source bytes: {path}")
            if check_pdf(data, source["url"]) != source["pages"]:
                raise ValueError(f"Changed source page count: {path}")
    print(f"PASS: {len(CLAIMS)} task schemas, closed-fragment policy checks, complete PDF manifests, "
          "byte counts and SHA-256 checks. Lean elaboration/axiom audit NOT performed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--check", action="store_true", help="read-only structural/hash/policy checks")
    parser.add_argument("--verify-symbols", action="store_true",
                        help="check primary pinned source declarations; not a kernel check")
    args = parser.parse_args()
    check_definitions()
    if args.check:
        check_records()
    else:
        if args.offline and args.verify_symbols:
            parser.error("--offline and --verify-symbols cannot be combined")
        build(offline=args.offline, verify_symbols=args.verify_symbols)


if __name__ == "__main__":
    main()
