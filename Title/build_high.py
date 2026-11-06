"""Build 90 original HIGH candidates in 30 explicitly related task families.

Only high/bench-high-*.json is written. This is corpus generation, not a Lean
runner. Main must compile every exact target/reference and audit dependencies
before promoting any record. Re-running preserves existing records by default;
--replace-candidates refreshes candidates only, never ready/rejected records.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parent
REV = "0df444a360eaa60ab8c11dca51a86af692955474"
LEAN_VERSION = "4.33.1"
RAW = f"https://raw.githubusercontent.com/leanprover-community/mathlib4/{REV}/"

# ASCII placeholders keep this authoring file portable; JSON contains real Lean.
SYMBOLS = {
    "AND": "\u2227", "OR": "\u2228", "IFF": "\u2194", "NE": "\u2260",
    "IN": "\u2208", "SUBSET": "\u2286", "INTER": "\u2229", "UNION": "\u222a",
    "SMUL": "\u2022", "LIN": "\u2192\u2097", "HOM": "\u2192*",
    "RHOM": "\u2192+*", "BOT": "\u22a5", "TOP": "\u22a4", "BULLET": "\u00b7",
    "INV": "\u207b\u00b9",
    "LARROW": "\u2190", "INF": "\u2293", "SUP": "\u2294",
    "MUL_INV_CANCEL0": "mul_inv_cancel\u2080",
    "INV_MUL_CANCEL0": "inv_mul_cancel\u2080",
}


def lean(text: str) -> str:
    text = dedent(text).strip()
    text = re.sub(r"\b(" + "|".join(SYMBOLS) + r")\b",
                  lambda m: SYMBOLS[m.group()], text)
    return text.replace("{{", "\u27e8").replace("}}", "\u27e9")


TASKS: list[dict] = []
FAMILIES: dict[str, dict] = {}


def family(key: str, area: str, title: str, reason: str, *sources: str) -> str:
    assert key not in FAMILIES
    FAMILIES[key] = {
        "area": area, "title": title, "reason": reason,
        "sources": list(sources), "ids": [],
    }
    return key


def add(key: str, slug: str, title: str, statement: str, formal: str, proof: str) -> None:
    fam = FAMILIES[key]
    task_id = f"bench-high-{key}-{slug}"
    variant = len(fam["ids"]) + 1
    TASKS.append({
        "id": task_id,
        "tier": "high",
        "title": title,
        "statement": statement,
        "formal_statement": lean(formal),
        "reference_proof": lean(proof),
        "imports": ["Mathlib"],
        "status": "candidate",
        "full_eligible": True,
        "origin": "original",
        "lean_project": "mathlib",
        "family_id": f"high-{key}",
        "variant": variant,
        "source": {
            "title": "Original graduate-entrance proof exercise; pinned API references",
            "url": RAW + fam["sources"][0],
            "api_references": [RAW + p for p in fam["sources"]],
            "license": "Original exercise and reference wrapper: repository MIT; Mathlib: Apache-2.0.",
            "attribution": "AI-authored original formulation and proof wrapper; no examination provenance claimed.",
            "accessed_at": "2026-09-17",
        },
        "tags": [
            "original-exam-style", fam["area"], f"family:high-{key}",
            f"split-group:high-{key}", f"variant:{variant:02d}",
            "related-variants-not-independent", "proof-regime:library-assisted",
            "difficulty:graduate-entrance-provisional", "calibration:non-empirical",
            f"lean:{LEAN_VERSION}", f"mathlib:{REV}",
        ],
        "difficulty_review": {
            "actor": "AI",
            "empirical": False,
            "tier": "high",
            "reason": fam["reason"],
        },
        "reference_validation": {
            "status": "pending",
            "live_compiled": False,
            "responsible": "main",
            "lean_version": LEAN_VERSION,
            "mathlib_commit": REV,
        },
        "readiness_notes": (
            "Closed-Prop target with explicit type and instance binders; prose describes "
            "exactly that target. AI topic-level difficulty judgment only, not empirical "
            "calibration or examination authentication. Full eligibility is a requested "
            "curation flag, not a compile receipt. Main must live-compile this exact target "
            "and tactic proof and audit dependencies on the pinned environment before "
            "status=ready or model sampling. Family variants are related and must share "
            "a split; 90 records do not mean 90 independent families."
        ),
    })
    fam["ids"].append(task_id)


def analysis_tasks() -> None:
    k = family(
        "a01-extrema", "analysis", "Compact extrema and uniform gaps",
        "Requires compactness, continuity of a derived function, attainment, and a "
        "global bound or strict uniform gap; graduate-entrance analysis scope.",
        "Mathlib/Topology/Order/Compact.lean",
    )
    add(k, "difference-max", "Attaining the largest separation of two functions",
        "Let s be a nonempty compact subset of a topological space X, and let "
        "f,g:X->R be continuous. Prove that some x in s maximizes |f(y)-g(y)| "
        "over all y in s.",
        """forall (X : Type) [TopologicalSpace X] (s : Set X) (f g : X -> Real),
          IsCompact s -> s.Nonempty -> Continuous f -> Continuous g ->
          exists x IN s, forall y IN s, |f y - g y| <= |f x - g x|""",
        """by
          intro X inst s f g hs hn hf hg
          have hc : Continuous (fun x => |f x - g x|) := (hf.sub hg).abs
          obtain {{x, hx, hm}} := hs.exists_isMaxOn hn hc.continuousOn
          exact {{x, hx, fun y hy => hm hy}}""")
    add(k, "positive-gap", "Strict positivity on a compact set is uniform",
        "Let s be a nonempty compact subset of a topological space X and "
        "f:X->R continuous. If f(x)>0 on s, prove there is a real d>0 "
        "such that d<=f(x) for every x in s.",
        """forall (X : Type) [TopologicalSpace X] (s : Set X) (f : X -> Real),
          IsCompact s -> s.Nonempty -> Continuous f -> (forall x IN s, 0 < f x) ->
          exists d : Real, 0 < d AND forall x IN s, d <= f x""",
        """by
          intro X inst s f hs hn hf hp
          obtain {{x, hx, hm}} := hs.exists_isMinOn hn hf.continuousOn
          have hd : 0 < f x := hp x hx
          exact {{f x, hd, fun y hy => hm hy}}""")
    add(k, "strict-comparison", "Pointwise strict comparison has a uniform margin",
        "Let f,g:X->R be continuous on a topological space and s a nonempty "
        "compact subset. If f(x)<g(x) for every x in s, prove there exists "
        "d>0 with f(x)+d<=g(x) for every x in s.",
        """forall (X : Type) [TopologicalSpace X] (s : Set X) (f g : X -> Real),
          IsCompact s -> s.Nonempty -> Continuous f -> Continuous g ->
          (forall x IN s, f x < g x) ->
          exists d : Real, 0 < d AND forall x IN s, f x + d <= g x""",
        """by
          intro X inst s f g hs hn hf hg hp
          have hc : Continuous (fun x => g x - f x) := hg.sub hf
          obtain {{x, hx, hm}} := hs.exists_isMinOn hn hc.continuousOn
          refine {{g x - f x, sub_pos.mpr (hp x hx), ?_}}
          intro y hy
          have hb := hm hy
          dsimp at hb
          linarith""")

    k = family(
        "a02-compact-images", "analysis", "Compact images and closed bounded ranges",
        "Combines continuous image compactness with separation or order boundedness; "
        "arbitrary spaces and sets, not a numerical continuity check.",
        "Mathlib/Topology/Order/Compact.lean",
        "Mathlib/Topology/Separation/Hausdorff.lean",
    )
    add(k, "closed-composite", "A composite image of a compact set is closed",
        "For topological spaces X,Y,Z with Z Hausdorff, a compact subset s of X, "
        "and continuous f:X->Y and g:Y->Z, prove that the image of s under "
        "x->g(f(x)) is both compact and closed.",
        """forall (X Y Z : Type) [TopologicalSpace X] [TopologicalSpace Y]
          [TopologicalSpace Z] [T2Space Z] (s : Set X) (f : X -> Y) (g : Y -> Z),
          IsCompact s -> Continuous f -> Continuous g ->
          IsCompact ((fun x => g (f x)) '' s) AND
          IsClosed ((fun x => g (f x)) '' s)""",
        """by
          intro X Y Z ix iy iz it s f g hs hf hg
          have hc := hs.image (hg.comp hf)
          exact {{hc, hc.isClosed}}""")
    add(k, "two-sided-bound", "Continuous compact images admit two-sided bounds",
        "If s is a compact subset of a topological space X and f:X->R is "
        "continuous, prove that there exist reals a,b such that a<=f(x)<=b "
        "for every x in s. No nonemptiness of s is assumed.",
        """forall (X : Type) [TopologicalSpace X] (s : Set X) (f : X -> Real),
          IsCompact s -> Continuous f ->
          exists a b : Real, forall x IN s, a <= f x AND f x <= b""",
        """by
          intro X inst s f hs hf
          have hc := hs.image hf
          obtain {{a, ha}} := hc.bddBelow
          obtain {{b, hb}} := hc.bddAbove
          refine {{a, b, ?_}}
          intro x hx
          have hm : f x IN f '' s := {{x, hx, rfl}}
          exact {{ha hm, hb hm}}""")
    add(k, "limit-in-image", "A limit of compact-image values is attained",
        "Let s be compact in a topological space X and f:X->R continuous. "
        "If every value of a real sequence v belongs to f(s) and v tends "
        "to l, prove that f(x)=l for some x in s.",
        """forall (X : Type) [TopologicalSpace X] (s : Set X) (f : X -> Real)
          (v : Nat -> Real) (l : Real), IsCompact s -> Continuous f ->
          (forall n, v n IN f '' s) -> Filter.Tendsto v Filter.atTop (nhds l) ->
          exists x IN s, f x = l""",
        """by
          intro X inst s f v l hs hf hv hl
          have hc : IsClosed (f '' s) := (hs.image hf).isClosed
          have hm : l IN f '' s := hc.mem_of_tendsto hl (Filter.Eventually.of_forall hv)
          exact hm""")

    k = family(
        "a03-heine-cantor", "analysis", "Nonlinear uniform continuity on compact spaces",
        "Uses Heine-Cantor after constructing nonlinear continuous maps, including "
        "preservation of Cauchy sequences. Library-assisted but global analysis.",
        "Mathlib/Topology/UniformSpace/HeineCantor.lean",
        "Mathlib/Topology/UniformSpace/Cauchy.lean",
    )
    add(k, "quadratic", "Uniform continuity of a quadratic energy on a compact space",
        "If X is a compact metric space and f,g:X->R are continuous, prove "
        "that x->f(x)^2+g(x)^2 is uniformly continuous.",
        """forall (X : Type) [MetricSpace X] [CompactSpace X] (f g : X -> Real),
          Continuous f -> Continuous g ->
          UniformContinuous (fun x => (f x)^2 + (g x)^2)""",
        """by
          intro X ix ic f g hf hg
          have hc : Continuous (fun x => (f x)^2 + (g x)^2) :=
            (hf.pow 2).add (hg.pow 2)
          exact hc.uniformContinuous""")
    add(k, "reciprocal", "Uniform continuity of a nowhere-zero reciprocal",
        "If X is a compact metric space and continuous f:X->R never vanishes, "
        "prove that x->1/f(x) is uniformly continuous.",
        """forall (X : Type) [MetricSpace X] [CompactSpace X] (f : X -> Real),
          Continuous f -> (forall x, f x NE 0) ->
          UniformContinuous (fun x => 1 / f x)""",
        """by
          intro X ix ic f hf hn
          have hc : Continuous (fun x => 1 / f x) := continuous_const.div hf hn
          exact hc.uniformContinuous""")
    add(k, "cauchy-image", "Continuous compact-domain maps preserve Cauchy sequences",
        "For a compact metric space X, a metric space Y, continuous f:X->Y "
        "and a Cauchy sequence u in X, prove that n->f(u(n)) is Cauchy.",
        """forall (X Y : Type) [MetricSpace X] [MetricSpace Y] [CompactSpace X]
          (f : X -> Y) (u : Nat -> X), Continuous f -> CauchySeq u ->
          CauchySeq (fun n => f (u n))""",
        """by
          intro X Y ix iy ic f u hf hu
          have huc : UniformContinuous f := hf.uniformContinuous
          exact huc.comp_cauchySeq hu""")

    k = family(
        "a04-cauchy-algebra", "analysis", "Completeness and nonlinear sequence algebra",
        "Obtains unknown limits from completeness before combining them through "
        "continuous algebraic operations; not merely simplifying an explicit limit.",
        "Mathlib/Topology/UniformSpace/Cauchy.lean",
        "Mathlib/Topology/Algebra/Ring/Basic.lean",
    )
    for slug, title, expr, lim, method in [
        ("sum", "A sum of two real Cauchy sequences has a limit",
         "u n + v n", "a + b", "ha.add hb"),
        ("product", "A product of two real Cauchy sequences has a limit",
         "u n * v n", "a * b", "ha.mul hb"),
        ("squared-gap", "The squared gap of two Cauchy sequences has a limit",
         "(u n - v n)^2", "(a - b)^2", "(ha.sub hb).pow 2"),
    ]:
        add(k, slug, title,
            f"For real Cauchy sequences u and v, prove there exist real limits "
            f"a of u and b of v such that the sequence {expr} tends to {lim}.",
            f"""forall u v : Nat -> Real, CauchySeq u -> CauchySeq v ->
              exists a b : Real, Filter.Tendsto u Filter.atTop (nhds a) AND
              Filter.Tendsto v Filter.atTop (nhds b) AND
              Filter.Tendsto (fun n => {expr}) Filter.atTop (nhds ({lim}))""",
            f"""by
              intro u v hu hv
              obtain {{{{a, ha}}}} := cauchySeq_tendsto_of_complete hu
              obtain {{{{b, hb}}}} := cauchySeq_tendsto_of_complete hv
              have hc := {method}
              exact {{{{a, b, ha, hb, hc}}}}""")

    k = family(
        "a05-closed-completeness", "analysis", "Limits of constrained Cauchy sequences",
        "Combines ambient completeness and closed-set limit preservation, with "
        "interval and nonlinear equality constraints as related specializations.",
        "Mathlib/Topology/UniformSpace/Cauchy.lean",
        "Mathlib/Topology/Separation/Hausdorff.lean",
    )
    add(k, "closed-set", "A Cauchy sequence in a closed set converges there",
        "In a complete metric space X, let s be closed and u a Cauchy sequence "
        "with all terms in s. Prove there exists l in s such that u tends to l.",
        """forall (X : Type) [MetricSpace X] [CompleteSpace X] (s : Set X)
          (u : Nat -> X), IsClosed s -> (forall n, u n IN s) -> CauchySeq u ->
          exists l IN s, Filter.Tendsto u Filter.atTop (nhds l)""",
        """by
          intro X ix ic s u hs hm hu
          obtain {{l, hl}} := cauchySeq_tendsto_of_complete hu
          have hs' : l IN s := hs.mem_of_tendsto hl (Filter.Eventually.of_forall hm)
          exact {{l, hs', hl}}""")
    add(k, "interval", "Interval constraints survive Cauchy completion",
        "If a real Cauchy sequence u satisfies a<=u(n)<=b for every n, "
        "prove that u converges to a real l satisfying a<=l<=b.",
        """forall (u : Nat -> Real) (a b : Real),
          CauchySeq u -> (forall n, a <= u n AND u n <= b) ->
          exists l : Real, (a <= l AND l <= b) AND
          Filter.Tendsto u Filter.atTop (nhds l)""",
        """by
          intro u a b hu hm
          obtain {{l, hl}} := cauchySeq_tendsto_of_complete hu
          have hmem : l IN Set.Icc a b :=
            isClosed_Icc.mem_of_tendsto hl (Filter.Eventually.of_forall hm)
          exact {{l, hmem, hl}}""")
    add(k, "continuous-equation", "A Cauchy sequence of solutions has a solution limit",
        "Let u be a real Cauchy sequence and f:R->R continuous. If f(u(n))=c "
        "for every n, prove that u converges to some l with f(l)=c.",
        """forall (u : Nat -> Real) (f : Real -> Real) (c : Real),
          CauchySeq u -> Continuous f -> (forall n, f (u n) = c) ->
          exists l : Real, Filter.Tendsto u Filter.atTop (nhds l) AND f l = c""",
        """by
          intro u f c hu hf he
          obtain {{l, hl}} := cauchySeq_tendsto_of_complete hu
          have hfl : Filter.Tendsto (fun n => f (u n)) Filter.atTop (nhds (f l)) :=
            (hf.tendsto l).comp hl
          have hc : Filter.Tendsto (fun n => f (u n)) Filter.atTop (nhds c) := by
            simpa only [he] using
              (tendsto_const_nhds : Filter.Tendsto (fun _ : Nat => c) Filter.atTop (nhds c))
          exact {{l, hl, tendsto_nhds_unique hfl hc}}""")

    k = family(
        "a06-monotone-limits", "analysis", "Bounded monotone convergence and order",
        "Requires completeness in order form and identification or comparison of "
        "limits of monotone sequences, a core graduate-entrance analysis topic.",
        "Mathlib/Topology/Order/IsLUB.lean",
        "Mathlib/Topology/Order/OrderClosed.lean",
    )
    add(k, "increasing", "The least-upper-bound limit of an increasing sequence",
        "Let u:N->R be monotone and have a bounded-above range. Prove that "
        "there exists l such that u tends to l and l is the least upper bound "
        "of the range of u.",
        """forall u : Nat -> Real, Monotone u -> BddAbove (Set.range u) ->
          exists l : Real, Filter.Tendsto u Filter.atTop (nhds l) AND
          IsLUB (Set.range u) l""",
        """by
          intro u hm hb
          have ht := tendsto_atTop_ciSup hm hb
          exact {{_, ht, isLUB_ciSup hb}}""")
    add(k, "decreasing", "The greatest-lower-bound limit of a decreasing sequence",
        "Let u:N->R be antitone and have a bounded-below range. Prove that "
        "there exists l such that u tends to l and l is the greatest lower "
        "bound of its range.",
        """forall u : Nat -> Real, Antitone u -> BddBelow (Set.range u) ->
          exists l : Real, Filter.Tendsto u Filter.atTop (nhds l) AND
          IsGLB (Set.range u) l""",
        """by
          intro u hm hb
          have ht := tendsto_atTop_ciInf hm hb
          exact {{_, ht, isGLB_ciInf hb}}""")
    add(k, "nested-bounds", "Increasing lower bounds and decreasing upper bounds",
        "Let u,v:N->R with u monotone, v antitone, and u(n)<=v(n) for every n. "
        "Prove that u and v converge to real limits a,b with a<=b.",
        """forall u v : Nat -> Real, Monotone u -> Antitone v ->
          (forall n, u n <= v n) ->
          exists a b : Real, Filter.Tendsto u Filter.atTop (nhds a) AND
          Filter.Tendsto v Filter.atTop (nhds b) AND a <= b""",
        """by
          intro u v hu hv huv
          have hbu : BddAbove (Set.range u) := by
            refine {{v 0, ?_}}
            rintro _ {{n, rfl}}
            exact (huv n).trans (hv (Nat.zero_le n))
          have hbv : BddBelow (Set.range v) := by
            refine {{u 0, ?_}}
            rintro _ {{n, rfl}}
            exact (hu (Nat.zero_le n)).trans (huv n)
          have ha := tendsto_atTop_ciSup hu hbu
          have hb := tendsto_atTop_ciInf hv hbv
          exact {{_, _, ha, hb, le_of_tendsto_of_tendsto ha hb
            (Filter.Eventually.of_forall huv)}}""")

    k = family(
        "a07-squeeze", "analysis", "Squeeze convergence and perturbations",
        "Uses a genuine sequence convergence argument with quantified error "
        "controls, including perturbations and nonlinear consequences.",
        "Mathlib/Topology/Order/Basic.lean",
        "Mathlib/Topology/Order/OrderClosed.lean",
    )
    add(k, "between", "Convergence of a sequence between equal-limit bounds",
        "If real sequences a and b both tend to l and a(n)<=u(n)<=b(n) "
        "for all n, prove that u tends to l and is Cauchy.",
        """forall (a u b : Nat -> Real) (l : Real),
          Filter.Tendsto a Filter.atTop (nhds l) ->
          Filter.Tendsto b Filter.atTop (nhds l) ->
          (forall n, a n <= u n AND u n <= b n) ->
          Filter.Tendsto u Filter.atTop (nhds l) AND CauchySeq u""",
        """by
          intro a u b l ha hb h
          have hu := tendsto_of_tendsto_of_tendsto_of_le_of_le ha hb
            (fun n => (h n).1) (fun n => (h n).2)
          exact {{hu, hu.cauchySeq}}""")
    add(k, "vanishing-error", "A vanishing absolute error preserves a limit",
        "If real sequences v and e tend respectively to l and 0, and "
        "|u(n)-v(n)|<=e(n) for every n, prove that u tends to l.",
        """forall (u v e : Nat -> Real) (l : Real),
          Filter.Tendsto v Filter.atTop (nhds l) ->
          Filter.Tendsto e Filter.atTop (nhds 0) ->
          (forall n, |u n - v n| <= e n) ->
          Filter.Tendsto u Filter.atTop (nhds l)""",
        """by
          intro u v e l hv he h
          have hlo : Filter.Tendsto (fun n => v n - e n) Filter.atTop (nhds l) := by
            simpa using hv.sub he
          have hhi : Filter.Tendsto (fun n => v n + e n) Filter.atTop (nhds l) := by
            simpa using hv.add he
          apply tendsto_of_tendsto_of_tendsto_of_le_of_le hlo hhi
          BULLET intro n
            have hh := (abs_le.mp (h n)).1
            linarith
          BULLET intro n
            have hh := (abs_le.mp (h n)).2
            linarith""")
    add(k, "nonnegative-square", "Vanishing domination forces squared convergence",
        "Let real sequences u,e satisfy 0<=u(n)<=e(n) for every n and e->0. "
        "Prove both u->0 and u(n)^2->0.",
        """forall u e : Nat -> Real,
          Filter.Tendsto e Filter.atTop (nhds 0) ->
          (forall n, 0 <= u n AND u n <= e n) ->
          Filter.Tendsto u Filter.atTop (nhds 0) AND
          Filter.Tendsto (fun n => (u n)^2) Filter.atTop (nhds 0)""",
        """by
          intro u e he h
          have hu : Filter.Tendsto u Filter.atTop (nhds 0) :=
            tendsto_of_tendsto_of_tendsto_of_le_of_le tendsto_const_nhds he
              (fun n => (h n).1) (fun n => (h n).2)
          exact {{hu, by simpa using hu.pow 2}}""")

    k = family(
        "a08-recurrence-limits", "analysis", "Limit equations for recurrent sequences",
        "Requires invariance of a limit under index shift, continuity, and uniqueness "
        "of limits before deriving an algebraic or fixed-point constraint.",
        "Mathlib/Topology/UniformSpace/Cauchy.lean",
        "Mathlib/Order/Filter/AtTopBot/Basic.lean",
    )
    add(k, "affine", "The necessary limit equation of an affine recurrence",
        "If a real sequence u tends to l and satisfies u(n+1)=a*u(n)+b "
        "for all n, prove (1-a)*l=b.",
        """forall (u : Nat -> Real) (a b l : Real),
          Filter.Tendsto u Filter.atTop (nhds l) ->
          (forall n, u (n+1) = a * u n + b) -> (1-a)*l = b""",
        """by
          intro u a b l hu hr
          have hs : Filter.Tendsto (fun n => u (n+1)) Filter.atTop (nhds l) :=
            hu.comp (Filter.tendsto_add_atTop_nat 1)
          have ha : Filter.Tendsto (fun n => a*u n+b) Filter.atTop (nhds (a*l+b)) :=
            (tendsto_const_nhds.mul hu).add tendsto_const_nhds
          have he : l = a*l+b := tendsto_nhds_unique (by simpa only [hr] using hs) ha
          linarith""")
    add(k, "fixed-point", "A convergent continuous iteration ends at a fixed point",
        "If continuous f:R->R and a real sequence u satisfy u(n+1)=f(u(n)) "
        "and u tends to l, prove f(l)=l.",
        """forall (f : Real -> Real) (u : Nat -> Real) (l : Real),
          Continuous f -> Filter.Tendsto u Filter.atTop (nhds l) ->
          (forall n, u (n+1) = f (u n)) -> f l = l""",
        """by
          intro f u l hf hu hr
          have hs : Filter.Tendsto (fun n => u (n+1)) Filter.atTop (nhds l) :=
            hu.comp (Filter.tendsto_add_atTop_nat 1)
          have hc := (hf.tendsto l).comp hu
          exact tendsto_nhds_unique hc (by simpa only [hr] using hs)""")
    add(k, "increments", "Convergent sequences have vanishing increments",
        "For a real sequence u tending to l, prove that its consecutive "
        "increments tend to zero and form a Cauchy sequence.",
        """forall (u : Nat -> Real) (l : Real),
          Filter.Tendsto u Filter.atTop (nhds l) ->
          Filter.Tendsto (fun n => u (n+1) - u n) Filter.atTop (nhds 0) AND
          CauchySeq (fun n => u (n+1) - u n)""",
        """by
          intro u l hu
          have hs : Filter.Tendsto (fun n => u (n+1)) Filter.atTop (nhds l) :=
            hu.comp (Filter.tendsto_add_atTop_nat 1)
          have hd : Filter.Tendsto (fun n => u (n+1) - u n) Filter.atTop (nhds 0) := by
            simpa using hs.sub hu
          exact {{hd, hd.cauchySeq}}""")

    k = family(
        "a09-subsequences", "analysis", "Compactness and convergent subsequences",
        "Extracts strictly increasing subsequences and combines compactness with "
        "continuity or the Cauchy property; a Bolzano-Weierstrass proof family.",
        "Mathlib/Topology/Sequences.lean",
        "Mathlib/Topology/UniformSpace/Cauchy.lean",
    )
    add(k, "interval", "A bounded real sequence has an interval-valued subsequential limit",
        "If a<=u(n)<=b for every n of a real sequence u, prove there exist "
        "l in [a,b] and a strictly increasing r:N->N such that u(r(n))->l.",
        """forall (u : Nat -> Real) (a b : Real),
          (forall n, a <= u n AND u n <= b) ->
          exists l IN Set.Icc a b, exists r : Nat -> Nat, StrictMono r AND
          Filter.Tendsto (fun n => u (r n)) Filter.atTop (nhds l)""",
        """by
          intro u a b h
          have hc : IsCompact (Set.Icc a b) := isCompact_Icc
          exact hc.tendsto_subseq h""")
    add(k, "continuous-observable", "A compact subsequence and its continuous observable",
        "In a metric space X, let s be compact, all u(n) belong to s, and "
        "f:X->R be continuous. Prove there exist l in s and strictly increasing "
        "r such that u(r(n))->l and f(u(r(n)))->f(l).",
        """forall (X : Type) [MetricSpace X] (s : Set X) (u : Nat -> X)
          (f : X -> Real), IsCompact s -> (forall n, u n IN s) -> Continuous f ->
          exists l IN s, exists r : Nat -> Nat, StrictMono r AND
          Filter.Tendsto (fun n => u (r n)) Filter.atTop (nhds l) AND
          Filter.Tendsto (fun n => f (u (r n))) Filter.atTop (nhds (f l))""",
        """by
          intro X inst s u f hs hm hf
          obtain {{l, hl, r, hr, hu}} := hs.tendsto_subseq hm
          have hv := (hf.tendsto l).comp hu
          exact {{l, hl, r, hr, hu, hv}}""")
    add(k, "cauchy-upgrade", "Compactness upgrades a Cauchy subsequence to full convergence",
        "In a metric space X, if all terms of a Cauchy sequence u lie in "
        "a compact set s, prove that u converges to an element of s. "
        "Ambient completeness is not assumed.",
        """forall (X : Type) [MetricSpace X] (s : Set X) (u : Nat -> X),
          IsCompact s -> (forall n, u n IN s) -> CauchySeq u ->
          exists l IN s, Filter.Tendsto u Filter.atTop (nhds l)""",
        """by
          intro X inst s u hs hm hc
          obtain {{l, hl, r, hr, hu}} := hs.tendsto_subseq hm
          have ht := tendsto_nhds_of_cauchySeq_of_subseq hc hr.tendsto_atTop hu
          exact {{l, hl, ht}}""")

    k = family(
        "a10-compact-constraints", "analysis", "Compact feasible sets from closed constraints",
        "Constructs closed nonlinear equality or inequality constraints and combines "
        "them with a compact feasible domain; distinct from just pointwise continuity.",
        "Mathlib/Topology/Order/OrderClosed.lean",
        "Mathlib/Topology/Compactness/Compact.lean",
    )
    for slug, title, condition, desc, closed in [
        ("equalizer", "A compact equality-constrained feasible set",
         "f x = g x", "f(x)=g(x)", "isClosed_eq hf hg"),
        ("comparison", "A compact inequality-constrained feasible set",
         "f x <= g x", "f(x)<=g(x)", "isClosed_le hf hg"),
        ("quadratic", "A compact quadratic-energy sublevel set",
         "(f x)^2 + (g x)^2 <= c", "f(x)^2+g(x)^2<=c",
         "isClosed_le ((hf.pow 2).add (hg.pow 2)) continuous_const"),
    ]:
        extra = " (c : Real)" if slug == "quadratic" else ""
        intro = " c" if slug == "quadratic" else ""
        add(k, slug, title,
            "For a topological space X, compact s contained in X and continuous "
            f"f,g:X->R{', and a real c' if extra else ''}, prove that the set "
            f"of x in s satisfying {desc} is compact.",
            f"""forall (X : Type) [TopologicalSpace X] (s : Set X)
              (f g : X -> Real){extra}, IsCompact s -> Continuous f -> Continuous g ->
              IsCompact (s INTER {{x | {condition}}})""",
            f"""by
              intro X inst s f g{intro} hs hf hg
              have hc : IsClosed {{x | {condition}}} := {closed}
              exact hs.inter_right hc""")

    k = family(
        "a11-intermediate-value", "analysis", "Crossings and interval fixed points",
        "Uses connectedness through the intermediate value theorem after constructing "
        "a difference function; proves existence rather than an explicit arithmetic identity.",
        "Mathlib/Topology/Order/IntermediateValue.lean",
    )
    add(k, "zero", "A continuous sign crossing has a zero",
        "If a<=b, f:R->R is continuous, f(a)<=0 and 0<=f(b), prove there "
        "is x in [a,b] with f(x)=0.",
        """forall (f : Real -> Real) (a b : Real), a <= b -> Continuous f ->
          f a <= 0 -> 0 <= f b -> exists x IN Set.Icc a b, f x = 0""",
        """by
          intro f a b hab hf ha hb
          have hm : (0 : Real) IN Set.Icc (f a) (f b) := {{ha, hb}}
          exact intermediate_value_Icc hab hf.continuousOn hm""")
    add(k, "equalizer", "Two continuous graphs that cross must meet",
        "If a<=b, f,g:R->R are continuous, f(a)<=g(a) and g(b)<=f(b), "
        "prove f(x)=g(x) for some x in [a,b].",
        """forall (f g : Real -> Real) (a b : Real), a <= b ->
          Continuous f -> Continuous g -> f a <= g a -> g b <= f b ->
          exists x IN Set.Icc a b, f x = g x""",
        """by
          intro f g a b hab hf hg ha hb
          have hc : Continuous (fun x => f x - g x) := hf.sub hg
          have hm : (0 : Real) IN Set.Icc (f a - g a) (f b - g b) :=
            {{sub_nonpos.mpr ha, sub_nonneg.mpr hb}}
          obtain {{x, hx, he}} := intermediate_value_Icc hab hc.continuousOn hm
          exact {{x, hx, sub_eq_zero.mp he}}""")
    add(k, "interval-fixed-point", "A continuous interval self-map has a fixed point",
        "If a<=b and continuous f:R->R maps [a,b] into itself, prove there "
        "exists x in [a,b] with f(x)=x.",
        """forall (f : Real -> Real) (a b : Real), a <= b -> Continuous f ->
          (forall x IN Set.Icc a b, f x IN Set.Icc a b) ->
          exists x IN Set.Icc a b, f x = x""",
        """by
          intro f a b hab hf hm
          have ha : a <= f a := (hm a {{le_rfl, hab}}).1
          have hb : f b <= b := (hm b {{hab, le_rfl}}).2
          exact exists_mem_Icc_isFixedPt hf.continuousOn hab ha hb""")

    k = family(
        "a12-dense-extension", "analysis", "Extending closed relations from dense sets",
        "Requires the closure characterization of density and closedness of "
        "continuous equalizers or order relations; global uniqueness reasoning.",
        "Mathlib/Topology/Separation/Hausdorff.lean",
        "Mathlib/Topology/Order/OrderClosed.lean",
    )
    for slug, title, condition, desc, closed in [
        ("agreement", "Continuous functions agreeing densely agree everywhere",
         "f x = g x", "f(x)=g(x)", "isClosed_eq hf hg"),
        ("order", "A continuous inequality on a dense set holds everywhere",
         "f x <= g x", "f(x)<=g(x)", "isClosed_le hf hg"),
        ("unit-circle", "A dense unit-circle identity extends everywhere",
         "(f x)^2 + (g x)^2 = 1", "f(x)^2+g(x)^2=1",
         "isClosed_eq ((hf.pow 2).add (hg.pow 2)) continuous_const"),
    ]:
        add(k, slug, title,
            "Let s be a dense subset of a topological space X and f,g:X->R "
            f"continuous. If {desc} for x in s, prove {desc} for every x in X.",
            f"""forall (X : Type) [TopologicalSpace X] (s : Set X) (f g : X -> Real),
              Dense s -> Continuous f -> Continuous g ->
              (forall x IN s, {condition}) -> forall x, {condition}""",
            f"""by
              intro X inst s f g hs hf hg h x
              have hc : IsClosed {{x | {condition}}} := {closed}
              have hsub : closure s SUBSET {{x | {condition}}} := closure_minimal h hc
              apply hsub
              rw [hs.closure_eq]
              exact Set.mem_univ x""")


def algebra_tasks() -> None:
    k = family(
        "b01-commutativity", "abstract-algebra", "Group commutativity criteria",
        "Extracts commutativity from identities in an arbitrary possibly nonabelian "
        "group using inverse reversal and cancellation, not finite enumeration.",
        "Mathlib/Algebra/Group/Basic.lean",
    )
    add(k, "squaring", "Multiplicative squaring forces an abelian group",
        "Let G be a group such that (ab)^2=a^2*b^2 for every a,b in G. "
        "Prove that a*b=b*a for every a,b.",
        """forall (G : Type) [Group G],
          (forall a b : G, (a*b)^2 = a^2*b^2) -> forall a b : G, a*b = b*a""",
        """by
          intro G inst h a b
          have hc : a * ((b*a)*b) = a * ((a*b)*b) := by
            simpa only [pow_two, mul_assoc] using h a b
          have hd : (b*a)*b = (a*b)*b := mul_left_cancel hc
          exact (mul_right_cancel hd).symm""")
    add(k, "inversion", "Multiplicative inversion forces an abelian group",
        "Let G be a group for which the inverse of ab equals a inverse times "
        "b inverse for every a,b. Prove G is commutative.",
        """forall (G : Type) [Group G],
          (forall a b : G, (a*b) INV = a INV * b INV) ->
          forall a b : G, a*b = b*a""",
        """by
          intro G inst h a b
          have hc : b*a = a*b := by
            simpa only [mul_inv_rev, inv_inv] using h (a INV) (b INV)
          exact hc.symm""")
    add(k, "involution-product", "When a product of two involutions is an involution",
        "For a group G and a,b with a*a=1 and b*b=1, prove that "
        "(a*b)*(a*b)=1 if and only if a*b=b*a.",
        """forall (G : Type) [Group G] (a b : G), a*a = 1 -> b*b = 1 ->
          ((a*b)*(a*b) = 1 IFF a*b = b*a)""",
        """by
          intro G inst a b ha hb
          have hi (x : G) (hx : x*x = 1) : x INV = x := by
            calc
              x INV = x INV * (x*x) := by rw [hx, mul_one]
              _ = x := by simp [mul_assoc]
          constructor
          BULLET intro hab
            calc
              a*b = (a*b) INV := (hi (a*b) hab).symm
              _ = b INV * a INV := mul_inv_rev a b
              _ = b*a := by rw [hi a ha, hi b hb]
          BULLET intro hc
            calc
              (a*b)*(a*b) = a*(b*a)*b := by group
              _ = a*(a*b)*b := by rw [hc]
              _ = (a*a)*(b*b) := by group
              _ = 1 := by rw [ha, hb, one_mul]""")

    k = family(
        "b02-kernel-fibers", "abstract-algebra", "Kernels, injectivity, and fibers",
        "Relates homomorphism kernels to injectivity and coset fibers by constructing "
        "quotient elements. This is structural group algebra rather than arithmetic.",
        "Mathlib/Algebra/Group/Subgroup/Ker.lean",
    )
    add(k, "injectivity", "A group homomorphism is injective exactly for trivial kernel",
        "For groups G,H and a homomorphism f:G->H, prove that f is injective "
        "if and only if every x with f(x)=1 equals 1.",
        """forall (G H : Type) [Group G] [Group H] (f : G HOM H),
          Function.Injective f IFF (forall x : G, f x = 1 -> x = 1)""",
        """by
          intro G H ig ih f
          constructor
          BULLET intro hf x hx
            apply hf
            simpa using hx
          BULLET intro hk a b hab
            have hz : f (a * b INV) = 1 := by simp [hab]
            have he : a * b INV = 1 := hk _ hz
            exact mul_inv_eq_one.mp he""")
    add(k, "coset-fiber", "Homomorphism fibers are translates of the kernel",
        "For groups G,H, a homomorphism f:G->H and a,b in G, prove that "
        "f(a)=f(b) if and only if a=b*k for some k with f(k)=1.",
        """forall (G H : Type) [Group G] [Group H] (f : G HOM H) (a b : G),
          f a = f b IFF exists k : G, f k = 1 AND a = b*k""",
        """by
          intro G H ig ih f a b
          constructor
          BULLET intro h
            have hk : f (b INV * a) = 1 := by simp [h]
            exact {{b INV * a, hk, by group}}
          BULLET rintro {{k, hk, he}}
            rw [he, map_mul, hk, mul_one]""")
    add(k, "composite-kernel", "A composite kernel criterion on the first image",
        "For homomorphisms f:G->H and g:H->K between groups, prove the equivalence: "
        "g(f(x))=1 implies f(x)=1 for all x; and equality g(f(a))=g(f(b)) "
        "implies f(a)=f(b) for all a,b.",
        """forall (G H K : Type) [Group G] [Group H] [Group K]
          (f : G HOM H) (g : H HOM K),
          (forall x, g (f x) = 1 -> f x = 1) IFF
          (forall a b, g (f a) = g (f b) -> f a = f b)""",
        """by
          intro G H K ig ih ik f g
          constructor
          BULLET intro h a b hab
            have hz : g (f (a*b INV)) = 1 := by simp [hab]
            have hh := h (a*b INV) hz
            have he : f a * (f b) INV = 1 := by simpa using hh
            exact mul_inv_eq_one.mp he
          BULLET intro h x hx
            have he : g (f x) = g (f 1) := by simpa using hx
            simpa using h x 1 he""")

    k = family(
        "b03-commutator-kernels", "abstract-algebra", "Normal kernels and abelian quotients",
        "Combines homomorphism laws, conjugation and commutator identities; "
        "surjectivity transfers a kernel condition to a global group structure.",
        "Mathlib/Algebra/Group/Subgroup/Ker.lean",
        "Mathlib/Algebra/Group/Basic.lean",
    )
    add(k, "conjugation", "A homomorphism kernel is invariant under conjugation",
        "For a group homomorphism f:G->H, an element x with f(x)=1 and any a, "
        "prove both a*x*a inverse and a inverse*x*a also map to 1.",
        """forall (G H : Type) [Group G] [Group H] (f : G HOM H) (a x : G),
          f x = 1 -> f (a*x*a INV) = 1 AND f (a INV*x*a) = 1""",
        """by
          intro G H ig ih f a x hx
          have hleft : f (a*x*a INV) = 1 := by simp [hx]
          have hright : f (a INV*x*a) = 1 := by simp [hx]
          exact {{hleft, hright}}""")
    add(k, "criterion", "Commuting images are characterized by a kernel commutator",
        "For a homomorphism f:G->H and a,b in G, prove that f(a),f(b) "
        "commute if and only if f(a*b*a inverse*b inverse)=1.",
        """forall (G H : Type) [Group G] [Group H] (f : G HOM H) (a b : G),
          f a * f b = f b * f a IFF f (a*b*a INV*b INV) = 1""",
        """by
          intro G H ig ih f a b
          have he : f (a*b*a INV*b INV) =
              (f a * f b) * (f b * f a) INV := by
            simp only [map_mul, map_inv, mul_inv_rev]
            group
          rw [he]
          exact mul_inv_eq_one.symm""")
    add(k, "surjective-abelian", "Killing all commutators makes a surjective image abelian",
        "Let f:G->H be a surjective group homomorphism. If every commutator "
        "a*b*a inverse*b inverse is in its kernel, prove that H is commutative.",
        """forall (G H : Type) [Group G] [Group H] (f : G HOM H),
          Function.Surjective f -> (forall a b : G, f (a*b*a INV*b INV) = 1) ->
          forall x y : H, x*y = y*x""",
        """by
          intro G H ig ih f hf hk x y
          obtain {{a, rfl}} := hf x
          obtain {{b, rfl}} := hf y
          have he : (f a * f b) * (f b * f a) INV = 1 := by
            simpa only [map_mul, map_inv, mul_inv_rev, mul_assoc] using hk a b
          exact mul_inv_eq_one.mp he""")

    k = family(
        "b04-subgroup-unions", "abstract-algebra", "The obstruction to a union of subgroups",
        "Requires a nontrivial element-choice and cancellation argument showing "
        "two incomparable subgroups cannot have a multiplicatively closed union.",
        "Mathlib/Algebra/Group/Subgroup/Basic.lean",
    )
    comparison = """
          have compare (H K : Subgroup G)
              (hc : forall a b : G, (a IN H OR a IN K) -> (b IN H OR b IN K) ->
                a*b IN H OR a*b IN K) : H <= K OR K <= H := by
            classical
            by_cases hHK : H <= K
            BULLET exact Or.inl hHK
            BULLET right
              obtain {{a, ha, haK}} := Set.not_subset.mp hHK
              intro b hb
              rcases hc a b (Or.inl ha) (Or.inr hb) with hab | hab
              BULLET have hm := H.mul_mem (H.inv_mem ha) hab
                simpa [mul_assoc] using hm
              BULLET have hm := K.mul_mem hab (K.inv_mem hb)
                have ha' : a IN K := by simpa [mul_assoc] using hm
                exact False.elim (haK ha')
    """
    add(k, "closure-comparable", "A multiplicatively closed subgroup union is comparable",
        "Let H,K be subgroups of G. Assume whenever a and b each belong to "
        "H or K, their product also belongs to H or K. Prove H<=K or K<=H.",
        """forall (G : Type) [Group G] (H K : Subgroup G),
          (forall a b : G, (a IN H OR a IN K) -> (b IN H OR b IN K) ->
            a*b IN H OR a*b IN K) -> H <= K OR K <= H""",
        "by\n          intro G inst H K hc\n" + comparison +
        "\n          exact compare H K hc")
    add(k, "cover", "A group is not the union of two proper subgroups",
        "Let H,K be subgroups of a group G and suppose every element of G "
        "belongs to H or K. Prove H=G or K=G.",
        """forall (G : Type) [Group G] (H K : Subgroup G),
          (forall x : G, x IN H OR x IN K) -> H = TOP OR K = TOP""",
        "by\n          intro G inst H K hcover\n" + comparison + """
          have hc := compare H K (fun a b _ _ => hcover (a*b))
          rcases hc with hHK | hKH
          BULLET right
            apply top_unique
            intro x _
            exact (hcover x).elim hHK id
          BULLET left
            apply top_unique
            intro x _
            exact (hcover x).elim id hKH""")
    add(k, "subgroup-equality", "A subgroup equal to a two-subgroup union equals one member",
        "If the carrier of a subgroup L is the union of the carriers of "
        "subgroups H and K of G, prove L=H or L=K.",
        """forall (G : Type) [Group G] (H K L : Subgroup G),
          (forall x : G, x IN L IFF x IN H OR x IN K) -> L = H OR L = K""",
        "by\n          intro G inst H K L he\n" + comparison + """
          have hc : H <= K OR K <= H := compare H K (by
            intro a b ha hb
            exact (he (a*b)).mp (L.mul_mem ((he a).mpr ha) ((he b).mpr hb)))
          rcases hc with hHK | hKH
          BULLET right
            apply SetLike.ext
            intro x
            rw [he x]
            exact {{fun h => h.elim hHK id, Or.inr}}
          BULLET left
            apply SetLike.ext
            intro x
            rw [he x]
            exact {{fun h => h.elim id hKH, Or.inl}}""")

    k = family(
        "b05-field-involutions", "abstract-algebra", "Trace, norm, and field involutions",
        "Studies an involutive field endomorphism through fixed elements, "
        "multiplicative norms and a characteristic-sensitive decomposition.",
        "Mathlib/Algebra/Field/Basic.lean",
        "Mathlib/Algebra/Ring/Hom/Defs.lean",
    )
    add(k, "trace-norm", "Trace and norm are fixed by a field involution",
        "Let K be a field and s:K->K a ring homomorphism with s(s(x))=x "
        "for every x. Prove that x+s(x) and x*s(x) are fixed by s.",
        """forall (K : Type) [Field K] (s : K RHOM K),
          (forall x, s (s x) = x) ->
          forall x, s (x+s x) = x+s x AND s (x*s x) = x*s x""",
        """by
          intro K inst s hs x
          have hi := hs x
          constructor
          BULLET simp [hi, add_comm]
          BULLET simp [hi, mul_comm]""")
    add(k, "multiplicative-norm", "The norm of a field involution is multiplicative and detects zero",
        "For a field K and involutive ring homomorphism s:K->K, prove for "
        "all x,y that (xy)*s(xy)=(x*s(x))*(y*s(y)), and that x*s(x)=0 "
        "if and only if x=0.",
        """forall (K : Type) [Field K] (s : K RHOM K),
          (forall x, s (s x) = x) -> forall x y,
          (x*y)*s (x*y) = (x*s x)*(y*s y) AND (x*s x = 0 IFF x = 0)""",
        """by
          intro K inst s hs x y
          have hinj : Function.Injective s := by
            intro a b h
            have hh := congrArg s h
            simpa only [hs] using hh
          constructor
          BULLET rw [map_mul]
            ring
          BULLET constructor
            BULLET intro hz
              rcases mul_eq_zero.mp hz with hx | hx
              BULLET exact hx
              BULLET apply hinj
                simpa using hx
            BULLET intro hx
              simp [hx]""")
    add(k, "decomposition", "Decomposition into fixed and sign-reversed parts",
        "Let K be a field with 2 nonzero and s an involutive ring endomorphism. "
        "Prove every x in K is a+b where s(a)=a and s(b)=-b.",
        """forall (K : Type) [Field K] (s : K RHOM K),
          (2 : K) NE 0 -> (forall x, s (s x) = x) ->
          forall x, exists a b : K, x = a+b AND s a = a AND s b = -b""",
        """by
          intro K inst s htwo hs x
          let a : K := (x+s x)/2
          let b : K := (x-s x)/2
          have htwo' : s (2 : K) = 2 := by simp
          refine {{a, b, ?_, ?_, ?_}}
          BULLET dsimp [a, b]
            field_simp [htwo]
            <;> ring
          BULLET dsimp [a]
            simp only [map_div, map_add, htwo', hs]
            ring
          BULLET dsimp [b]
            simp only [map_div, map_sub, htwo', hs]
            ring""")

    k = family(
        "b06-field-embeddings", "abstract-algebra", "Reconstructing field embedding properties",
        "Derives unity, injectivity, or preservation of inverses from raw additive "
        "and multiplicative laws, using field inverses and nontriviality.",
        "Mathlib/Algebra/Field/Basic.lean",
    )
    add(k, "unity", "A nonzero multiplicative additive field map preserves unity",
        "Let K,L be fields and f:K->L preserve addition and multiplication. "
        "If f is nonzero at some a, prove f(0)=0 and f(1)=1.",
        """forall (K L : Type) [Field K] [Field L] (f : K -> L),
          (forall x y, f (x+y) = f x + f y) ->
          (forall x y, f (x*y) = f x * f y) ->
          (exists a, f a NE 0) -> f 0 = 0 AND f 1 = 1""",
        """by
          intro K L ik il f ha hm hn
          obtain {{a, ha0}} := hn
          have hz : f 0 = 0 := by
            have hh := ha 0 0
            simp only [add_zero] at hh
            linear_combination -hh
          have hp : (f 1 - 1) * f a = 0 := by
            have hh := hm 1 a
            simp only [one_mul] at hh
            linear_combination -hh
          have ho : f 1 = 1 := sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_right ha0)
          exact {{hz, ho}}""")
    add(k, "injective", "A unital additive multiplicative field map is injective",
        "Let K,L be fields and f:K->L preserve addition and multiplication "
        "with f(1)=1. Prove f is injective, without assuming it is bundled "
        "as a ring homomorphism.",
        """forall (K L : Type) [Field K] [Field L] (f : K -> L),
          (forall x y, f (x+y) = f x + f y) ->
          (forall x y, f (x*y) = f x * f y) -> f 1 = 1 ->
          Function.Injective f""",
        """by
          intro K L ik il f ha hm ho
          have hker (x : K) (hx : f x = 0) : x = 0 := by
            by_contra hn
            have hh := hm x (x INV)
            rw [MUL_INV_CANCEL0 hn, ho, hx, zero_mul] at hh
            exact one_ne_zero hh
          intro x y hxy
          have hd : f (x-y) = 0 := by
            have hh := ha (x-y) y
            rw [sub_add_cancel] at hh
            linear_combination hxy - hh
          exact sub_eq_zero.mp (hker (x-y) hd)""")
    add(k, "negation-inverse", "A raw field embedding preserves negatives and inverses",
        "For fields K,L and an additive, multiplicative f:K->L with f(1)=1, "
        "prove for every nonzero x that f(-x)=-f(x) and "
        "f(x inverse)=(f(x)) inverse.",
        """forall (K L : Type) [Field K] [Field L] (f : K -> L),
          (forall x y, f (x+y) = f x + f y) ->
          (forall x y, f (x*y) = f x * f y) -> f 1 = 1 ->
          forall x : K, x NE 0 -> f (-x) = -f x AND f (x INV) = (f x) INV""",
        """by
          intro K L ik il f ha hm ho x hx
          have hz : f 0 = 0 := by
            have hh := ha 0 0
            simp only [add_zero] at hh
            linear_combination -hh
          have hp : f x * f (x INV) = 1 := by
            rw [LARROW hm, MUL_INV_CANCEL0 hx, ho]
          have hn : f x NE 0 := by
            intro hh
            rw [hh, zero_mul] at hp
            exact zero_ne_one hp
          constructor
          BULLET have hh := ha x (-x)
            rw [add_neg_cancel, hz] at hh
            linear_combination -hh
          BULLET calc
              f (x INV) = (f x) INV * (f x * f (x INV)) := by
                rw [LARROW mul_assoc, INV_MUL_CANCEL0 hn, one_mul]
              _ = (f x) INV := by rw [hp, mul_one]""")

    k = family(
        "b07-characteristic-two", "abstract-algebra", "Frobenius in finite characteristic-two fields",
        "Uses characteristic two to control the squaring map, proves its injectivity "
        "algebraically, then uses finiteness to obtain square roots and uniqueness.",
        "Mathlib/Algebra/Field/Basic.lean",
        "Mathlib/Data/Fintype/Card.lean",
    )
    square_injective = """
          have hi : Function.Injective (fun x : K => x^2) := by
            intro x y hxy
            have hp : (x-y)*(x-y) = 0 := by
              linear_combination hxy - (x*y-y^2)*htwo
            exact sub_eq_zero.mp ((mul_eq_zero.mp hp).elim id id)
    """
    add(k, "frobenius-laws", "Squaring is additive and multiplicative in characteristic two",
        "For a field K with 2=0, prove that squaring preserves both addition "
        "and multiplication for all x,y in K.",
        """forall (K : Type) [Field K], (2 : K) = 0 -> forall x y : K,
          (x+y)^2 = x^2+y^2 AND (x*y)^2 = x^2*y^2""",
        """by
          intro K inst htwo x y
          have hc : (2 : K)*x*y = 0 := by rw [htwo, zero_mul, zero_mul]
          constructor
          BULLET linear_combination hc
          BULLET ring""")
    add(k, "surjective", "Every element of a finite characteristic-two field is a square",
        "For a finite field K with 2=0, prove every a in K has a square root.",
        """forall (K : Type) [Field K] [Finite K], (2 : K) = 0 ->
          forall a : K, exists x : K, x^2 = a""",
        "by\n          intro K inst ifin htwo\n" + square_injective + """
          have hs := Finite.surjective_of_injective hi
          exact hs""")
    add(k, "unique-root", "Square roots are unique in a finite characteristic-two field",
        "For a finite field K with 2=0, prove every a has exactly one square root.",
        """forall (K : Type) [Field K] [Finite K], (2 : K) = 0 ->
          forall a : K, exists! x : K, x^2 = a""",
        "by\n          intro K inst ifin htwo a\n" + square_injective + """
          obtain {{x, hx}} := Finite.surjective_of_injective hi a
          refine {{x, hx, ?_}}
          intro y hy
          exact hi (hy.trans hx.symm)""")

    k = family(
        "b08-quadratic-roots", "abstract-algebra", "Root structure and coefficient rigidity over fields",
        "Uses zero divisors, cancellation and polynomial elimination over an "
        "arbitrary field to prove root-count and coefficient-rigidity statements.",
        "Mathlib/Algebra/Field/Basic.lean",
    )
    root_relations = """
          have hp : (r-s)*(r+s+b) = 0 := by linear_combination hr - hs
          have he : r+s+b = 0 :=
            (mul_eq_zero.mp hp).resolve_left (sub_ne_zero.mpr hrs)
          have hb : b = -(r+s) := by linear_combination he
          have hc : c = r*s := by linear_combination hr - r*he
    """
    add(k, "coefficients", "Two distinct roots determine monic quadratic coefficients",
        "In a field K, if distinct r,s are roots of x^2+b*x+c, prove "
        "b=-(r+s) and c=r*s.",
        """forall (K : Type) [Field K] (b c r s : K),
          r NE s -> r^2+b*r+c = 0 -> s^2+b*s+c = 0 ->
          b = -(r+s) AND c = r*s""",
        "by\n          intro K inst b c r s hrs hr hs\n" + root_relations +
        "\n          exact {{hb, hc}}")
    add(k, "all-roots", "A monic quadratic has no third root",
        "In a field K, let distinct r,s be roots of x^2+b*x+c. Prove every "
        "root x equals r or s.",
        """forall (K : Type) [Field K] (b c r s : K),
          r NE s -> r^2+b*r+c = 0 -> s^2+b*s+c = 0 ->
          forall x : K, x^2+b*x+c = 0 -> x = r OR x = s""",
        "by\n          intro K inst b c r s hrs hr hs\n" + root_relations + """
          intro x hx
          have hf : (x-r)*(x-s) = 0 := by
            rw [hb, hc] at hx
            linear_combination hx
          exact (mul_eq_zero.mp hf).imp sub_eq_zero.mp sub_eq_zero.mp""")
    add(k, "three-root-rigidity", "Three distinct roots force a quadratic to vanish identically",
        "For a field K, if a*x^2+b*x+c vanishes at pairwise distinct r,s,t, "
        "prove a=b=c=0.",
        """forall (K : Type) [Field K] (a b c r s t : K),
          r NE s -> r NE t -> s NE t ->
          a*r^2+b*r+c = 0 -> a*s^2+b*s+c = 0 -> a*t^2+b*t+c = 0 ->
          a = 0 AND b = 0 AND c = 0""",
        """by
          intro K inst a b c r s t hrs hrt hst hr hs ht
          have hp : (r-s)*(a*(r+s)+b) = 0 := by linear_combination hr - hs
          have hq : (r-t)*(a*(r+t)+b) = 0 := by linear_combination hr - ht
          have h1 := (mul_eq_zero.mp hp).resolve_left (sub_ne_zero.mpr hrs)
          have h2 := (mul_eq_zero.mp hq).resolve_left (sub_ne_zero.mpr hrt)
          have hd : a*(s-t) = 0 := by linear_combination h1 - h2
          have ha : a = 0 := (mul_eq_zero.mp hd).resolve_right (sub_ne_zero.mpr hst)
          have hb : b = 0 := by simpa [ha] using h1
          have hc : c = 0 := by simpa [ha, hb] using hr
          exact {{ha, hb, hc}}""")


def linear_algebra_tasks() -> None:
    det = "Mathlib/LinearAlgebra/Matrix/Determinant/Basic.lean"
    finite = "Mathlib/LinearAlgebra/FiniteDimensional/Lemmas.lean"
    linear = "Mathlib/LinearAlgebra/Basic.lean"
    k = family(
        "c01-determinant-identities", "linear-algebra", "Determinant constraints from operator identities",
        "Transfers matrix polynomial identities to scalar determinant constraints "
        "and resolves idempotent, involutive or nilpotent alternatives.",
        det,
    )
    add(k, "idempotent", "The determinant of an idempotent matrix is zero or one",
        "For a square real matrix A indexed by an arbitrary finite type, "
        "prove A*A=A implies det(A)=0 or det(A)=1.",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A : Matrix n n Real),
          A*A = A -> Matrix.det A = 0 OR Matrix.det A = 1""",
        """by
          intro n ifin idec A h
          have hd : Matrix.det A * Matrix.det A = Matrix.det A := by
            simpa only [Matrix.det_mul] using congrArg Matrix.det h
          have hf : Matrix.det A * (Matrix.det A - 1) = 0 := by nlinarith
          exact (mul_eq_zero.mp hf).imp id sub_eq_zero.mp""")
    add(k, "involution", "The determinant of a real involution is a sign",
        "For a finite square real matrix A with A*A=I, prove det(A)=1 "
        "or det(A)=-1.",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A : Matrix n n Real),
          A*A = 1 -> Matrix.det A = 1 OR Matrix.det A = -1""",
        """by
          intro n ifin idec A h
          have hd : Matrix.det A * Matrix.det A = 1 := by
            simpa only [Matrix.det_mul, Matrix.det_one] using congrArg Matrix.det h
          exact mul_self_eq_one_iff.mp hd""")
    add(k, "nilpotent", "A nilpotent matrix of positive size has zero determinant",
        "For a square real matrix A indexed by a nonempty finite type and "
        "a positive natural k, prove A^k=0 implies det(A)=0.",
        """forall (n : Type) [Fintype n] [DecidableEq n] [Nonempty n]
          (A : Matrix n n Real) (k : Nat), 0 < k -> A^k = 0 -> Matrix.det A = 0""",
        """by
          intro n ifin idec ine A k hk h
          have hd : (Matrix.det A)^k = 0 := by
            simpa only [Matrix.det_pow, Matrix.det_zero] using congrArg Matrix.det h
          by_contra hn
          exact pow_ne_zero k hn hd""")

    k = family(
        "c02-similarity", "linear-algebra", "Intertwining and determinant invariants",
        "Uses nonsingular change-of-coordinates and determinant cancellation, "
        "including all scalar shifts rather than only a fixed matrix value.",
        det,
    )
    add(k, "conjugation", "Conjugation preserves determinant",
        "For finite square real matrices A,P,Q with P*Q=I, prove "
        "det(P*A*Q)=det(A).",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A P Q : Matrix n n Real),
          P*Q = 1 -> Matrix.det (P*A*Q) = Matrix.det A""",
        """by
          intro n ifin idec A P Q hp
          have hd : Matrix.det P * Matrix.det Q = 1 := by
            simpa only [Matrix.det_mul, Matrix.det_one] using congrArg Matrix.det hp
          rw [Matrix.det_mul, Matrix.det_mul]
          calc
            Matrix.det P * Matrix.det A * Matrix.det Q =
                Matrix.det A * (Matrix.det P * Matrix.det Q) := by ring
            _ = Matrix.det A := by rw [hd, mul_one]""")
    add(k, "intertwiner", "A nonsingular intertwiner preserves determinant",
        "For finite square real matrices A,B,P with A*P=P*B and det(P) "
        "nonzero, prove det(A)=det(B).",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A B P : Matrix n n Real),
          A*P = P*B -> Matrix.det P NE 0 -> Matrix.det A = Matrix.det B""",
        """by
          intro n ifin idec A B P h hp
          have hd : Matrix.det A * Matrix.det P = Matrix.det P * Matrix.det B := by
            simpa only [Matrix.det_mul] using congrArg Matrix.det h
          have hz : (Matrix.det A - Matrix.det B) * Matrix.det P = 0 := by
            nlinarith
          exact sub_eq_zero.mp ((mul_eq_zero.mp hz).resolve_right hp)""")
    add(k, "shifted-determinants", "Intertwining preserves every shifted determinant",
        "For finite square real matrices A,B,P with A*P=P*B and det(P) "
        "nonzero, prove for every real t that det(t*I-A)=det(t*I-B).",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A B P : Matrix n n Real),
          A*P = P*B -> Matrix.det P NE 0 ->
          forall t : Real, Matrix.det (t SMUL (1 : Matrix n n Real) - A) =
            Matrix.det (t SMUL (1 : Matrix n n Real) - B)""",
        """by
          intro n ifin idec A B P h hp t
          have hs : (t SMUL (1 : Matrix n n Real)-A)*P =
              P*(t SMUL (1 : Matrix n n Real)-B) := by
            simp only [sub_mul, mul_sub, smul_mul_assoc, mul_smul_comm, one_mul, mul_one, h]
          have hd := congrArg Matrix.det hs
          simp only [Matrix.det_mul] at hd
          have hz : (Matrix.det (t SMUL (1 : Matrix n n Real)-A) -
              Matrix.det (t SMUL (1 : Matrix n n Real)-B)) * Matrix.det P = 0 := by
            nlinarith
          exact sub_eq_zero.mp ((mul_eq_zero.mp hz).resolve_right hp)""")

    k = family(
        "c03-trace", "linear-algebra", "Trace cyclicity and commutator obstructions",
        "Uses trace cyclicity to prove invariance and rule out a scalar commutator "
        "in positive dimension; quantified matrix results, not numerical traces.",
        "Mathlib/LinearAlgebra/Matrix/Trace.lean",
    )
    add(k, "commutator", "A matrix commutator has trace zero",
        "For any finite square real matrices A,B, prove trace(A*B-B*A)=0.",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A B : Matrix n n Real),
          Matrix.trace (A*B-B*A) = 0""",
        """by
          intro n ifin idec A B
          have hc := Matrix.trace_mul_comm A B
          rw [Matrix.trace_sub, hc, sub_self]""")
    add(k, "scalar-obstruction", "A scalar matrix commutator must be zero",
        "For real (n+1)-by-(n+1) matrices A,B and a real c, prove "
        "A*B-B*A=c*I implies c=0.",
        """forall (n : Nat) (A B : Matrix (Fin (n+1)) (Fin (n+1)) Real) (c : Real),
          A*B-B*A = c SMUL (1 : Matrix (Fin (n+1)) (Fin (n+1)) Real) -> c = 0""",
        """by
          intro n A B c h
          have ht := congrArg Matrix.trace h
          simp only [Matrix.trace_sub, Matrix.trace_smul, Matrix.trace_one,
            Fintype.card_fin, smul_eq_mul] at ht
          have hc := Matrix.trace_mul_comm A B
          have hz : c * ((n+1 : Nat) : Real) = 0 := by linarith
          have hn : ((n+1 : Nat) : Real) NE 0 := by positivity
          exact (mul_eq_zero.mp hz).resolve_right hn""")
    add(k, "conjugation", "A two-sided-coordinate trace invariant",
        "For finite square real matrices A,P,Q with Q*P=I, prove "
        "trace(P*A*Q)=trace(A).",
        """forall (n : Type) [Fintype n] [DecidableEq n] (A P Q : Matrix n n Real),
          Q*P = 1 -> Matrix.trace (P*A*Q) = Matrix.trace A""",
        """by
          intro n ifin idec A P Q h
          have hc := Matrix.trace_mul_cycle P A Q
          calc
            Matrix.trace (P*A*Q) = Matrix.trace (Q*P*A) := hc
            _ = Matrix.trace A := by rw [h, one_mul]""")

    k = family(
        "c04-eigenvalue-constraints", "linear-algebra", "Polynomial identities constrain eigenvalues",
        "Applies operator polynomial identities to a nonzero eigenvector and "
        "cancels scalar multiplication before classifying scalar roots.",
        linear,
        "Mathlib/LinearAlgebra/Eigenspace/Basic.lean",
    )
    add(k, "projector", "An idempotent operator has only eigenvalues zero and one",
        "Let T be a real linear endomorphism of a real vector space V with "
        "T(T(x))=T(x). If nonzero v satisfies T(v)=a*v, prove a=0 or a=1.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v : V) (a : Real),
          (forall x, T (T x) = T x) -> v NE 0 -> T v = a SMUL v -> a = 0 OR a = 1""",
        """by
          intro V iv im T v a ht hv he
          have hh : (a*a) SMUL v = a SMUL v := by
            simpa only [he, map_smul, smul_smul] using ht v
          have hz : (a*a-a) SMUL v = 0 := by rw [sub_smul, hh, sub_self]
          have hs : a*a-a = 0 := (smul_eq_zero.mp hz).resolve_right hv
          have hp : a*(a-1) = 0 := by nlinarith
          exact (mul_eq_zero.mp hp).imp id sub_eq_zero.mp""")
    add(k, "involution", "An involutive operator has only sign eigenvalues",
        "Let T be a real linear endomorphism with T(T(x))=x for every x. "
        "If nonzero v satisfies T(v)=a*v, prove a=1 or a=-1.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v : V) (a : Real),
          (forall x, T (T x) = x) -> v NE 0 -> T v = a SMUL v ->
          a = 1 OR a = -1""",
        """by
          intro V iv im T v a ht hv he
          have hh : (a*a) SMUL v = v := by
            simpa only [he, map_smul, smul_smul] using ht v
          have hz : (a*a-1) SMUL v = 0 := by rw [sub_smul, hh, one_smul, sub_self]
          have hs : a*a-1 = 0 := (smul_eq_zero.mp hz).resolve_right hv
          exact mul_self_eq_one_iff.mp (by linarith)""")
    add(k, "square-zero", "A square-zero operator has only the zero eigenvalue",
        "Let T be a real linear endomorphism with T(T(x))=0 for every x. "
        "If nonzero v satisfies T(v)=a*v, prove a=0.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v : V) (a : Real),
          (forall x, T (T x) = 0) -> v NE 0 -> T v = a SMUL v -> a = 0""",
        """by
          intro V iv im T v a ht hv he
          have hh : (a*a) SMUL v = 0 := by
            simpa only [he, map_smul, smul_smul] using ht v
          have hs : a*a = 0 := (smul_eq_zero.mp hh).resolve_right hv
          exact (mul_eq_zero.mp hs).elim id id""")

    k = family(
        "c05-eigenspace-independence", "linear-algebra", "Separation of distinct eigenspaces",
        "Compares two eigenvalue equations and uses nonzero-vector scalar "
        "cancellation to prove intersection or linear-independence conclusions.",
        "Mathlib/LinearAlgebra/Eigenspace/Basic.lean",
        "Mathlib/Tactic/Module.lean",
    )
    add(k, "intersection", "Distinct eigenspaces intersect only at zero",
        "For a real linear T:V->V, if a and b are distinct and v satisfies "
        "both T(v)=a*v and T(v)=b*v, prove v=0.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v : V) (a b : Real),
          a NE b -> T v = a SMUL v -> T v = b SMUL v -> v = 0""",
        """by
          intro V iv im T v a b hab ha hb
          have hz : (a-b) SMUL v = 0 := by
            rw [sub_smul, LARROW ha, LARROW hb, sub_self]
          exact (smul_eq_zero.mp hz).resolve_left (sub_ne_zero.mpr hab)""")
    add(k, "two-vector-independence", "Eigenvectors for distinct eigenvalues are independent",
        "Let nonzero v,w in a real vector space be eigenvectors of T "
        "with distinct eigenvalues a,b. Prove any relation c*v+d*w=0 "
        "has c=d=0.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v w : V) (a b : Real),
          v NE 0 -> w NE 0 -> a NE b -> T v = a SMUL v -> T w = b SMUL w ->
          forall c d : Real, c SMUL v + d SMUL w = 0 -> c = 0 AND d = 0""",
        """by
          intro V iv im T v w a b hv hw hab htv htw c d h
          have ht : (c*a) SMUL v + (d*b) SMUL w = 0 := by
            simpa only [map_add, map_smul, htv, htw, smul_smul, map_zero]
              using congrArg T h
          have hz : (d*(b-a)) SMUL w = 0 := by
            calc
              (d*(b-a)) SMUL w =
                  ((c*a) SMUL v + (d*b) SMUL w) -
                    a SMUL (c SMUL v + d SMUL w) := by module
              _ = 0 := by rw [ht, h, smul_zero, sub_self]
          have hp : d*(b-a) = 0 := (smul_eq_zero.mp hz).resolve_right hw
          have hd : d = 0 := (mul_eq_zero.mp hp).resolve_right (sub_ne_zero.mpr hab.symm)
          have hc : c SMUL v = 0 := by simpa [hd] using h
          exact {{(smul_eq_zero.mp hc).resolve_right hv, hd}}""")
    add(k, "sum-obstruction", "Adding a different nonzero eigenvector leaves the first eigenspace",
        "If T(v)=a*v and T(w)=b*w with a!=b and w nonzero, prove that "
        "T(v+w) is not a*(v+w). The vector v need not be nonzero.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          (T : V LIN[Real] V) (v w : V) (a b : Real),
          a NE b -> w NE 0 -> T v = a SMUL v -> T w = b SMUL w ->
          T (v+w) NE a SMUL (v+w)""",
        """by
          intro V iv im T v w a b hab hw htv htw h
          have he : a SMUL v + b SMUL w = a SMUL v + a SMUL w := by
            simpa only [map_add, htv, htw, smul_add] using h
          have hc : b SMUL w = a SMUL w := add_left_cancel he
          have hz : (b-a) SMUL w = 0 := by rw [sub_smul, hc, sub_self]
          have hh : b-a = 0 := (smul_eq_zero.mp hz).resolve_right hw
          exact hab (sub_eq_zero.mp hh).symm""")

    k = family(
        "c06-projector-decomposition", "linear-algebra", "Kernel and image decomposition of projections",
        "Constructs the kernel/image components of an idempotent linear map "
        "and proves their intersection or uniqueness properties.",
        linear,
    )
    add(k, "decomposition", "Every vector splits into a kernel part and a fixed part",
        "If a real linear endomorphism P satisfies P(P(x))=P(x), prove "
        "every v can be written u+w with P(u)=0 and P(w)=w.",
        """forall (V : Type) [AddCommGroup V] [Module Real V] (P : V LIN[Real] V),
          (forall x, P (P x) = P x) -> forall v,
          exists u w : V, v = u+w AND P u = 0 AND P w = w""",
        """by
          intro V iv im P hp v
          have hk : P (v-P v) = 0 := by rw [map_sub, hp, sub_self]
          exact {{v-P v, P v, by abel, hk, hp v}}""")
    add(k, "intersection", "A projection's image meets its kernel trivially",
        "If P is an idempotent real linear endomorphism, prove that "
        "any v in its image with P(v)=0 must be zero.",
        """forall (V : Type) [AddCommGroup V] [Module Real V] (P : V LIN[Real] V),
          (forall x, P (P x) = P x) -> forall v : V,
          v IN P.range -> P v = 0 -> v = 0""",
        """by
          intro V iv im P hp v hv hz
          obtain {{x, hx}} := hv
          have hf : P v = v := by
            rw [LARROW hx, hp]
          exact hf.symm.trans hz""")
    add(k, "unique-fixed-component", "The fixed component of a projection is unique",
        "If P is an idempotent real linear endomorphism, prove for each v "
        "there exists exactly one w with P(w)=w and P(v-w)=0.",
        """forall (V : Type) [AddCommGroup V] [Module Real V] (P : V LIN[Real] V),
          (forall x, P (P x) = P x) -> forall v : V,
          exists! w : V, P w = w AND P (v-w) = 0""",
        """by
          intro V iv im P hp v
          have hk : P (v-P v) = 0 := by rw [map_sub, hp, sub_self]
          refine {{P v, {{hp v, hk}}, ?_}}
          intro w hw
          have he : P v - w = 0 := by simpa only [map_sub, hw.1] using hw.2
          exact (sub_eq_zero.mp he).symm""")

    k = family(
        "c07-square-zero-rank", "linear-algebra", "Rank restrictions for square-zero operators",
        "Proves image inclusion in the kernel, then combines dimension "
        "monotonicity and rank-nullity; equality has a structural conclusion.",
        finite,
        "Mathlib/LinearAlgebra/Dimension/Finite.lean",
    )
    rank_setup = """
          have hinc : T.range <= T.ker := by
            rintro y {{x, rfl}}
            exact ht x
          have hle : Module.finrank Real T.range <= Module.finrank Real T.ker :=
            Submodule.finrank_mono hinc
          have hdim := T.finrank_range_add_finrank_ker
    """
    prefix = """forall (V : Type) [AddCommGroup V] [Module Real V]
          [FiniteDimensional Real V] (T : V LIN[Real] V),
          (forall x, T (T x) = 0) -> """
    add(k, "rank-bound", "A square-zero operator has rank at most half the dimension",
        "For a square-zero real linear endomorphism T of a finite-dimensional "
        "V, prove twice the dimension of its image is at most dim(V).",
        prefix + "2 * Module.finrank Real T.range <= Module.finrank Real V",
        "by\n          intro V iv im ifin T ht\n" + rank_setup + "\n          omega")
    add(k, "nullity-bound", "A square-zero operator has a kernel of at least half dimension",
        "For a square-zero real linear endomorphism T of a finite-dimensional "
        "V, prove dim(V) is at most twice the dimension of its kernel.",
        prefix + "Module.finrank Real V <= 2 * Module.finrank Real T.ker",
        "by\n          intro V iv im ifin T ht\n" + rank_setup + "\n          omega")
    add(k, "maximal-rank", "Equality in the square-zero rank bound identifies image and kernel",
        "For a square-zero real linear endomorphism T of finite-dimensional V, "
        "if dim(V) equals twice the dimension of its image, prove its "
        "image equals its kernel.",
        prefix + """Module.finrank Real V = 2 * Module.finrank Real T.range ->
          T.range = T.ker""",
        "by\n          intro V iv im ifin T ht he\n" + rank_setup + """
          have heq : Module.finrank Real T.range = Module.finrank Real T.ker := by omega
          exact Submodule.eq_of_le_of_finrank_eq hinc heq""")

    k = family(
        "c08-subspace-dimensions", "linear-algebra", "Dimension formula and intersection obstructions",
        "Uses the Grassmann dimension formula and ambient dimension bounds to "
        "prove nontrivial intersection, spanning, or codimension inequalities.",
        finite,
    )
    pre = """forall (V : Type) [AddCommGroup V] [Module Real V]
          [FiniteDimensional Real V] (S T : Submodule Real V), """
    add(k, "forced-intersection", "Large subspaces have nonzero intersection",
        "For subspaces S,T of a finite-dimensional real V, prove that "
        "dim(V)<dim(S)+dim(T) implies S intersect T is not the zero subspace.",
        pre + """Module.finrank Real V < Module.finrank Real S + Module.finrank Real T ->
          S INF T NE BOT""",
        """by
          intro V iv im ifin S T h
          have hd := Submodule.finrank_sup_add_finrank_inf_eq S T
          have hb : Module.finrank Real (S SUP T : Submodule Real V) <=
              Module.finrank Real V := Submodule.finrank_le _
          have hp : 0 < Module.finrank Real (S INF T : Submodule Real V) := by omega
          intro hz
          rw [hz, Submodule.finrank_bot] at hp
          omega""")
    add(k, "direct-sum-spans", "Disjoint subspaces of complementary dimensions span",
        "For subspaces S,T of finite-dimensional real V with zero "
        "intersection and dim(S)+dim(T)=dim(V), prove their sum is all of V.",
        pre + """S INF T = BOT ->
          Module.finrank Real S + Module.finrank Real T = Module.finrank Real V ->
          S SUP T = TOP""",
        """by
          intro V iv im ifin S T hi hd
          have h := Submodule.finrank_sup_add_finrank_inf_eq S T
          rw [hi, Submodule.finrank_bot, add_zero, hd] at h
          exact Submodule.eq_top_of_finrank_eq h""")
    add(k, "intersection-lower-bound", "A dimension lower bound for an intersection",
        "For subspaces S,T of finite-dimensional real V, prove "
        "dim(S)+dim(T)<=dim(V)+dim(S intersect T).",
        pre + """Module.finrank Real S + Module.finrank Real T <=
          Module.finrank Real V + Module.finrank Real (S INF T : Submodule Real V)""",
        """by
          intro V iv im ifin S T
          have hd := Submodule.finrank_sup_add_finrank_inf_eq S T
          have hb : Module.finrank Real (S SUP T : Submodule Real V) <=
              Module.finrank Real V := Submodule.finrank_le _
          omega""")

    k = family(
        "c09-finite-inverses", "linear-algebra", "Finite-dimensional inverse and cancellation phenomena",
        "Uses finite-dimensional injectivity-surjectivity equivalence after "
        "constructing injectivity from a left inverse; includes uniqueness and cancellation.",
        finite,
    )
    invert_setup = """
          have hi : Function.Injective f := by
            intro x y h
            calc
              x = g (f x) := (hg x).symm
              _ = g (f y) := congrArg g h
              _ = y := hg y
          have hs : Function.Surjective f :=
            (LinearMap.injective_iff_surjective_of_finrank_eq_finrank
              (f := f) rfl).mp hi
    """
    add(k, "left-is-right", "A left inverse in finite dimension is a right inverse",
        "For real linear endomorphisms f,g of finite-dimensional V, if "
        "g(f(x))=x for every x, prove f(g(y))=y for every y.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          [FiniteDimensional Real V] (f g : V LIN[Real] V),
          (forall x, g (f x) = x) -> forall y, f (g y) = y""",
        "by\n          intro V iv im ifin f g hg\n" + invert_setup + """
          intro y
          obtain {{x, rfl}} := hs y
          rw [hg]""")
    add(k, "unique-left-inverse", "A finite-dimensional linear map has at most one left inverse",
        "For real linear endomorphisms f,g,h of finite-dimensional V, if "
        "g(f(x))=x and h(f(x))=x for every x, prove g=h.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          [FiniteDimensional Real V] (f g h : V LIN[Real] V),
          (forall x, g (f x) = x) -> (forall x, h (f x) = x) -> g = h""",
        "by\n          intro V iv im ifin f g h hg hh\n" + invert_setup + """
          apply LinearMap.ext
          intro y
          obtain {{x, rfl}} := hs y
          rw [hg, hh]""")
    add(k, "right-cancellation", "Injective finite-dimensional maps permit right cancellation",
        "Let f,g,h be real linear endomorphisms of finite-dimensional V. "
        "If f is injective and g(f(x))=h(f(x)) for all x, prove g=h.",
        """forall (V : Type) [AddCommGroup V] [Module Real V]
          [FiniteDimensional Real V] (f g h : V LIN[Real] V),
          Function.Injective f -> (forall x, g (f x) = h (f x)) -> g = h""",
        """by
          intro V iv im ifin f g h hf he
          have hs : Function.Surjective f :=
            (LinearMap.injective_iff_surjective_of_finrank_eq_finrank
              (f := f) rfl).mp hf
          apply LinearMap.ext
          intro y
          obtain {{x, rfl}} := hs y
          exact he x""")

    k = family(
        "c10-odd-determinants", "linear-algebra", "Odd-dimensional determinant obstructions",
        "Combines determinant parity, transpose or anticommutation, and "
        "nonvanishing constraints to derive singularity or impossibility.",
        det,
        "Mathlib/Algebra/Ring/Parity.lean",
    )
    add(k, "skew-singular", "An odd-dimensional skew-symmetric real matrix is singular",
        "For an odd natural n and real n-by-n A with transpose(A)=-A, "
        "prove det(A)=0.",
        """forall (n : Nat) (A : Matrix (Fin n) (Fin n) Real),
          Odd n -> A.transpose = -A -> Matrix.det A = 0""",
        """by
          intro n A hn ha
          have hd := congrArg Matrix.det ha
          simp only [Matrix.det_transpose, Matrix.det_neg, Fintype.card_fin,
            hn.neg_one_pow, neg_one_mul] at hd
          linarith""")
    add(k, "anticommuting", "Anticommuting odd-dimensional real matrices cannot both be nonsingular",
        "For odd n and real n-by-n matrices A,B satisfying A*B=-(B*A), "
        "prove det(A)=0 or det(B)=0.",
        """forall (n : Nat) (A B : Matrix (Fin n) (Fin n) Real),
          Odd n -> A*B = -(B*A) -> Matrix.det A = 0 OR Matrix.det B = 0""",
        """by
          intro n A B hn h
          have hd := congrArg Matrix.det h
          simp only [Matrix.det_mul, Matrix.det_neg, Fintype.card_fin,
            hn.neg_one_pow, neg_one_mul] at hd
          have hz : Matrix.det A * Matrix.det B = 0 := by nlinarith
          exact mul_eq_zero.mp hz""")
    add(k, "no-skew-orthogonal", "No odd-dimensional real matrix is both skew-symmetric and orthogonal",
        "For odd n and real n-by-n A with transpose(A)=-A, prove "
        "transpose(A)*A is not the identity.",
        """forall (n : Nat) (A : Matrix (Fin n) (Fin n) Real),
          Odd n -> A.transpose = -A -> A.transpose*A NE 1""",
        """by
          intro n A hn ha ho
          have hd := congrArg Matrix.det ha
          simp only [Matrix.det_transpose, Matrix.det_neg, Fintype.card_fin,
            hn.neg_one_pow, neg_one_mul] at hd
          have hz : Matrix.det A = 0 := by linarith
          have hi := congrArg Matrix.det ho
          simp only [Matrix.det_mul, Matrix.det_transpose, Matrix.det_one, hz, zero_mul] at hi
          exact zero_ne_one hi""")


def build_tasks() -> list[dict]:
    TASKS.clear()
    FAMILIES.clear()
    analysis_tasks()
    algebra_tasks()
    linear_algebra_tasks()
    assert len(TASKS) == 90
    assert len(FAMILIES) == 30
    assert all(len(f["ids"]) == 3 for f in FAMILIES.values())
    assert len({t["id"] for t in TASKS}) == len(TASKS)
    assert len({t["formal_statement"] for t in TASKS}) == len(TASKS)
    return TASKS


def validate_static(tasks: list[dict]) -> None:
    # Reuse the repository schema and term policy without invoking the runner.
    sys.path.insert(0, str(ROOT.parent))
    from leanbenchmark.domain import Task
    from leanbenchmark.verifier import validate_fragment

    for task in tasks:
        Task.model_validate(task)
        formal, proof = task["formal_statement"], task["reference_proof"]
        validate_fragment(formal)
        validate_fragment(proof, proof=True)
        assert formal.startswith("forall "), task["id"]
        assert re.search(r"\b(have|let)\b", proof), task["id"]
        assert task["status"] == "candidate" and task["full_eligible"] is True
        assert task["difficulty_review"]["actor"] == "AI"
        assert task["difficulty_review"]["empirical"] is False
        assert len(task["difficulty_review"]["reason"]) > 50
        assert task["reference_validation"]["live_compiled"] is False
        assert not re.search(r"\b(" + "|".join(SYMBOLS) + r")\b", formal + proof)
        assert "{{" not in proof and "}}" not in proof


def manifest() -> dict:
    return {
        "records": len(TASKS),
        "families": len(FAMILIES),
        "records_per_family": 3,
        "areas": dict(Counter(t["tags"][1] for t in TASKS)),
        "status": "candidate",
        "live_Lean_compilation": "not run; main is responsible before readiness",
        "lean_version": LEAN_VERSION,
        "mathlib_commit": REV,
        "family_manifest": {
            key: {"title": fam["title"], "area": fam["area"], "ids": fam["ids"]}
            for key, fam in FAMILIES.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="Validate generated records and compare existing JSON; write nothing.")
    parser.add_argument("--manifest", action="store_true",
                        help="Print the family manifest as JSON; write nothing.")
    parser.add_argument("--replace-candidates", action="store_true",
                        help="Refresh existing candidates; refuse ready/rejected records.")
    args = parser.parse_args()
    tasks = build_tasks()
    validate_static(tasks)
    if args.manifest:
        print(json.dumps(manifest(), ensure_ascii=True, indent=2))
        return

    folder = ROOT / "high"
    expected = {task["id"] + ".json" for task in tasks}
    extra = {p.name for p in folder.glob("bench-high-*.json")} - expected
    if extra:
        raise RuntimeError(f"Unexpected HIGH bench files; refusing to alter them: {sorted(extra)}")

    pending: list[tuple[Path, dict]] = []
    for task in tasks:
        path = folder / (task["id"] + ".json")
        if path.exists():
            existing = json.loads(path.read_text(encoding="utf-8"))
            if existing == task:
                continue
            if args.check or not args.replace_candidates:
                raise RuntimeError(f"Existing record differs; not overwriting: {path}")
            if existing.get("status") != "candidate" or existing.get("id") != task["id"]:
                raise RuntimeError(f"Refusing to overwrite a noncandidate or foreign record: {path}")
        elif args.check:
            raise RuntimeError(f"Missing generated record: {path}")
        pending.append((path, task))

    if not args.check:
        for path, task in pending:
            path.write_text(json.dumps(task, ensure_ascii=True, indent=2) + "\n", encoding="ascii")
    mode = "Checked" if args.check else "Generated"
    print(f"{mode} {len(tasks)} HIGH candidates in {len(FAMILIES)} families (3 each).")
    print("Areas: analysis=36; abstract-algebra=24; linear-algebra=30.")
    print("Static schema/term-policy checks passed. Live Lean compilation: NOT RUN.")
    print("All status=candidate, full_eligible=true; empirical difficulty review=false.")
    print("Use --manifest for the complete family-to-ID mapping.")


if __name__ == "__main__":
    main()
