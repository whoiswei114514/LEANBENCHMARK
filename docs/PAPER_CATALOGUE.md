# Paper-Based XHIGH Catalogue

Curated 2026-09-17. 26 closed-target, nonempty-reference candidates; 9 paper families; full-run XHIGH quota: 20.

Required baseline: Lean `v4.33.1`, mathlib `0df444a360eaa60ab8c11dca51a86af692955474`, only `import Mathlib`.

## Admission Is Not Verification

Every record is `status: candidate`, `full_eligible: true`. Eligibility is a nomination for the full run, not a claim of compilation, axiom clearance, independent review, or empirically demonstrated XHIGH difficulty. `difficulty_review.actor` is `AI curator`; `empirical` is false. Main must compile and audit references before promoting readiness. No user-requested model run was initiated by this builder.

Proofs deliberately permit library-assisted retrieval, including reuse of a full theorem. Paper-level mathematical scope must not be confused with difficulty under unrestricted Mathlib retrieval. Hall and unweighted consequences may be easier than the regularity targets; this is disclosed, not measured away.

## Scope And Dependence

Different claims from one research paper have precise theorem/equation locators. They share `paperfamily:` tags and are correlated. Finite/infinite Hall differ by the unrestricted index cardinality, not notation. Nullstellensatz representation and nonvanishing are separately stated Theorems 1.1 and 1.2. Daykin and Sperner are explicitly disclosed specializations; no claim of 26 independent papers is made.

No empty cap-set, sunflower, or Huang target is used. The six legacy flat XHIGH files are untouched and are not included in this catalogue's count. Erdos-Szekeres is not included because the identified Archive declaration is not supplied by `import Mathlib`.

## Folder Contract

Each `Title/xigh/paper-*/` has `task.json`, `sources.json`, an original `README.md`, and complete downloaded PDFs under `papers/`. `source_files` records the primary URL, SHA-256 of actual bytes, license, page count and byte count. Multi-paper folders contain every listed paper, not abstracts or clipped pages. The main folder reader must read all of them and must report truncation/extraction failures.

**Scan warning:** Ahlswede-Zhang's 15-page institutional PDF is image-only. The claims on printed pp. 137-139 were visually inspected. Render/OCR every page for a full source-context run; empty `pypdf` output is not successful source ingestion.

Most primary PDFs retain copyright and are local private inputs. Main must ignore nonredistributable PDFs and OCR text in git; this task does not edit the shared root `.gitignore`. Always retain public `sources.json` link/hash manifests. The Dillies-Mehta paper explicitly carries CC-BY-4.0. No lengthy copied paper text is put into public task summaries.

## Rebuild And Check

```powershell
.\.venv\Scripts\python.exe Title\build_paper_tasks.py --verify-symbols
.\.venv\Scripts\python.exe Title\build_paper_tasks.py --check
.\.venv\Scripts\python.exe Title\build_paper_tasks.py --offline
```

The builder uses verified HTTPS with bounded retries, checks PDF headers/page counts, and reuses matching URL/hash bytes across folders. Offline mode needs existing manifests and their matching files. `--verify-symbols` checks declaration presence at the pinned revision; it does not compile Lean. `--check` validates records, hashes, and the repository's fragment policy without writing or calling a solver. Rebuilding restores candidate metadata; do not run it over separately curated/promoted records without reconciling those edits first.

## Tasks

| Task Folder | Family | Claim Locator | Pinned Declaration |
| --- | --- | --- | --- |
| `paper-alon-nullstellensatz-ideal` | `alon1999` | Theorem 1.1, manuscript p. 1; proof pp. 2-3, including the subring assertion | `MvPolynomial.combinatorial_nullstellensatz_exists_linearCombination` |
| `paper-alon-nullstellensatz-nonvanishing` | `alon1999` | Theorem 1.2, manuscript p. 2; proof p. 3 | `MvPolynomial.combinatorial_nullstellensatz_exists_eval_nonzero` |
| `paper-alon-chevalley-warning` | `alon1999` | Theorem 3.1 and its proof, manuscript p. 4 | `char_dvd_card_solutions_of_fintype_sum_lt` |
| `paper-alon-cauchy-davenport` | `alon1999` | Theorem 3.2, manuscript pp. 4-5 | `ZMod.cauchy_davenport` |
| `paper-erdos-ginzburg-ziv` | `erdos-ginzburg-ziv1961` | 1961 paper: opening theorem and both pages of proof; Alon manuscript p. 17 distinguishes the full theorem from prime-only Proposition 8.2 | `Int.erdos_ginzburg_ziv_multiset` |
| `paper-petridis-minimal-growth` | `petridis2011` | Proposition 2.1, pp. 5-6 | `Finset.pluennecke_petridis_inequality_mul` |
| `paper-petridis-pluennecke-ruzsa` | `petridis2011` | Theorem 1.2, p. 2, proved in Section 3, pp. 7-8 | `Finset.pluennecke_ruzsa_inequality_pow_div_pow_mul` |
| `paper-tao-ruzsa-triangle` | `tao2008` | Tao Lemma 3.2, p. 5, displayed measure inequality and Example 2.3, p. 4; Petridis Lemma 4.2, p. 8 | `Finset.ruzsa_triangle_inequality_div_div_div` |
| `paper-tao-ruzsa-covering` | `tao2008` | Tao Lemma 3.6, p. 7, second orientation; Petridis Lemma 4.1, p. 8 | `Finset.ruzsa_covering_mul` |
| `paper-tao-signed-product-growth` | `tao2008` | Lemma 3.4 and its induction, p. 6, in the discrete setting of Example 2.3 | `Finset.small_alternating_pow_of_small_tripling` |
| `paper-dillies-mehta-regularity` | `dillies-mehta2022` | Theorem 1, p. 9:3; effective formal statement, Section 3.5, p. 9:10 | `szemeredi_regularity` |
| `paper-dillies-mehta-triangle-counting` | `dillies-mehta2022` | Lemma 3, p. 9:5; triangle_counting2, Section 4, p. 9:11 | `SimpleGraph.triangle_counting` |
| `paper-dillies-mehta-triangle-removal` | `dillies-mehta2022` | Theorem 2, p. 9:4; Section 4, triangle_removal, p. 9:13 | `SimpleGraph.triangle_removal`, `SimpleGraph.triangleRemovalBound_pos` |
| `paper-dillies-mehta-roth` | `dillies-mehta2022` | Theorem 4, p. 9:5; Section 5, roth, p. 9:15 | `roth_3ap_theorem_nat` |
| `paper-ahlswede-zhang-identity` | `ahlswede-zhang1990` | Theorem 1, printed p. 138; definitions (1.1)-(1.2), p. 137 | `AhlswedeZhang.infSum_eq_one` |
| `paper-ahlswede-zhang-lym` | `ahlswede-zhang1990` | Proof of Theorem 1, printed p. 138, displayed reciprocal-binomial sum; equivalent layer form (2.1), p. 139 | `Finset.lubell_yamamoto_meshalkin_inequality_sum_inv_choose` |
| `paper-ahlswede-zhang-sperner` | `ahlswede-zhang1990` | Section 2, equation (2.2), printed p. 139, specialization c(i)=1; Sperner/LYM chain count on p. 138 | `IsAntichain.sperner` |
| `paper-ahlswede-daykin-four-functions` | `ahlswede-daykin1978-1979` | 1978 Theorem 1 and its distributive-lattice corollary, p. 183; 1979 Section 9, (9.1)-(9.2), p. 286 | `four_functions_theorem` |
| `paper-ahlswede-daykin-cardinality` | `ahlswede-daykin1978-1979` | 1979 Section 9.I, (9.3), p. 287; 1978 distributive-lattice corollary | `Finset.le_card_infs_mul_card_sups` |
| `paper-ahlswede-daykin-marica-schoenheim` | `ahlswede-daykin1978-1979` | 1979 Section 9.I(a), equation (9.4) and its proof, p. 287 | `Finset.card_le_card_diffs` |
| `paper-ahlswede-daykin-harris-kleitman` | `ahlswede-daykin1978-1979` | 1979 Section 9.I(c), equation (9.6), p. 287, on the Boolean lattice | `IsUpperSet.card_inter_le_finset` |
| `paper-ahlswede-daykin-correlations` | `ahlswede-daykin1978-1979` | 1979 Section 9.III, (9.10)-(9.12), p. 288; equal-total-mass normalization | `holley` |
| `paper-ahlswede-daykin-fkg` | `ahlswede-daykin1978-1979` | 1979 Section 9.IV, equations (9.13)-(9.14), pp. 288-289 | `fkg` |
| `paper-erdos-bertrand` | `erdos1932` | Opening paragraph, p. 194; Sections 4-5, pp. 197-198, including the finite-small-n bridge | `Nat.exists_prime_lt_and_le_two_mul` |
| `paper-gusakov-mehta-miller-hall` | `gusakov-mehta-miller2021` | Theorem 2.1.3, p. 3; Section 3.1, pp. 5-6 | `Finset.all_card_le_biUnion_card_iff_existsInjective'` |
| `paper-gusakov-mehta-miller-infinite-hall` | `gusakov-mehta-miller2021` | Theorem 2.1.4 and compactness proof sketch, p. 3; Section 3.4, pp. 11-13, discusses the authors' countable formalization | `Finset.all_card_le_biUnion_card_iff_exists_injective` |

## Primary Papers

### alon1999

Noga Alon. *Combinatorial Nullstellensatz*. Combinatorics, Probability and Computing 8, 7-29; author manuscript, 26 PDF pages.
Primary full-paper URL: https://web.math.princeton.edu/~nalon/PDFS/null2.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### egz1961

Paul Erdos, Abraham Ginzburg, Abraham Ziv. *Theorem in the additive number theory*. Bulletin of the Research Council of Israel 10F; institutional two-page reprint.
Primary full-paper URL: https://www.renyi.hu/~p_erdos/1961-25.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### erdos1932

Paul Erdos. *Beweis eines Satzes von Tschebyschef*. Acta Scientiarum Mathematicarum (Szeged) 5, 194-198.
Primary full-paper URL: https://www.renyi.hu/~p_erdos/1932-01.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### petridis2011

Giorgis Petridis. *New Proofs of Plunnecke-type Estimates for Product Sets in Groups*. arXiv:1101.3507v3, 24 June 2011; Mathematika 58 (2012), 31-44.
Primary full-paper URL: https://arxiv.org/pdf/1101.3507

Rights: Author-submitted arXiv preprint; no blanket redistribution permission inferred. Keep the downloaded PDF private and publish its link/hash manifest only.

### tao2008

Terence Tao. *Product set estimates for non-commutative groups*. Combinatorica 28, 547-594; arXiv:math/0601431v3, 26 October 2011.
Primary full-paper URL: https://arxiv.org/pdf/math/0601431

Rights: Author-submitted arXiv preprint; no blanket redistribution permission inferred. Keep the downloaded PDF private and publish its link/hash manifest only.

### dillies-mehta2022

Yael Dillies, Bhavik Mehta. *Formalising Szemeredi's Regularity Lemma in Lean*. ITP 2022, LIPIcs 237, 9:1-9:19; DOI 10.4230/LIPIcs.ITP.2022.9.
Primary full-paper URL: https://drops.dagstuhl.de/storage/00lipics/lipics-vol237-itp2022/LIPIcs.ITP.2022.9/LIPIcs.ITP.2022.9.pdf

Rights: CC-BY-4.0, as stated on PDF page 1. Attribution: Yael Dillies and Bhavik Mehta.

### ahlswede-daykin1978

Rudolf Ahlswede, David E. Daykin. *An Inequality for the Weights of Two Families of Sets, Their Unions and Intersections*. Z. Wahrscheinlichkeitstheorie verw. Gebiete 43, 183-185.
Primary full-paper URL: https://www.math.uni-bielefeld.de/ahlswede/homepage/public/30.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### ahlswede-daykin1979

Rudolf Ahlswede, David E. Daykin. *Inequalities for a Pair of Maps S x S to S with S a Finite Set*. Mathematische Zeitschrift 165, 267-289.
Primary full-paper URL: https://www.math.uni-bielefeld.de/ahlswede/homepage/public/33.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### ahlswede-zhang1990

Rudolf Ahlswede, Zhen Zhang. *An Identity in Combinatorial Extremal Theory*. Advances in Mathematics 80, 137-151.
Primary full-paper URL: https://www.math.uni-bielefeld.de/ahlswede/homepage/public/65.pdf

Rights: Copyright retained by the authors/publisher. Publicly accessible primary-host copy; no redistribution permission inferred. PDF is a local, private research input, not covered by the repository MIT license. Publish the link/hash manifest only.

### gusakov-mehta-miller2021

Alena Gusakov, Bhavik Mehta, Kyle A. Miller. *Formalizing Hall's Marriage Theorem in Lean*. arXiv:2101.00127v1, 1 January 2021.
Primary full-paper URL: https://arxiv.org/pdf/2101.00127

Rights: Author-submitted arXiv preprint; no blanket redistribution permission inferred. Keep the downloaded PDF private and publish its link/hash manifest only.

## Verification Ledger

Builder creation and static/hash checks are separate from mathematical verification. The JSON baseline starts with `execution: not-run` and `axiom_audit: not-run`. Only actual runner receipts may establish passes. No Docker image is built here.
