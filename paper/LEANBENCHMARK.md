# LEANBENCHMARK: A Source-to-Proof Evaluation Protocol for Language-Model Agents

**Original research design and protocol specification. Version 0.2, September 14, 2026.**

**Attribution.** The benchmark idea and principal protocol requirements were proposed by the human user commissioning this project; the person's name was not provided. Repository code and this manuscript were implemented and drafted by AI, OpenAI Codex. This attribution is not a claim of independent human manuscript review, a named academic affiliation, or experimental validation.

## Abstract

Language models can produce persuasive mathematical explanations without proving the intended claim; conversely, a checked formal proof can establish a poorly chosen specification. LEANBENCHMARK is a source-aware evaluation design that separates source fidelity, immutable target identity, and formal verification. Its implemented proof solver receives a curated Lean proposition and returns a tactic proof, optionally repairing it using compiler diagnostics. It does not independently formalize arbitrary papers or author arbitrary repositories. The proposed complete suite contains 246 tasks in six strata, weighted to 1230 points. All credited submissions require QED under a declared trust policy. The three lower strata require automatic verification only after task admission; the next additionally requires independent agent review; the highest two additionally require both agent and human approval. Daily generation and arXiv discovery supply candidates, while advanced research challenges require fixed, versioned curation. The development corpus contains 220 parameterized smoke-test seeds, 18 curriculum-reference candidates, six paper-level candidates and eleven fixed advanced candidates; it is not a difficulty-validated benchmark. We specify scoring, release snapshots, resource accounting, permissions, review evidence, contamination controls, and prospective ablations. Library-assisted proof construction may expose useful evidence about reading, Lean coding, retrieval, and debugging, but these are hypotheses about evaluation value, not measured superiority. No model-comparison experiments, calibrated difficulty estimates, review-reliability results, or security-audit results are reported.

## 1. Motivation and Contribution

A useful mathematical assistant must do more than finish a short proof when its formal statement and relevant lemmas are already supplied. In practical work, the assistant must locate a claim in a document, recover notation and assumptions, choose representations, search an evolving library, and debug executable proof code. Each transition creates a failure mode: an omitted hypothesis, a library convention mismatch, an unjustified auxiliary lemma, or a successful proof of a weaker proposition.

LEANBENCHMARK uses this chain to motivate the protocol, while its current solver evaluates the narrower source-to-locked-target segment. Its central distinction is between **formal validity**, **target identity**, and **source fidelity**. Formal validity concerns a proof term under declared trusted assumptions. Target identity concerns the exact theorem the evaluator authorized. Source fidelity concerns whether that theorem adequately represents the requested mathematics. None substitutes for the other two. The protocol requires lower-tier source fidelity to be established during task admission; higher-tier review additionally examines the frozen specification and the submitted proof. Curator effort must not be misattributed to the solving model.

The proposed contributions are a source-aware task contract; a fixed, weighted, six-tier protocol; a tier-dependent review policy layered on mandatory QED; and an evaluation design that exposes provenance, contamination, resource budgets, and uncertainty. The implementation architecture is described as a contract for the repository, not evidence that every safeguard has already been implemented or independently audited. Passing application tests is not, by itself, validation of this protocol's scientific claims.

<!-- pagebreak -->

## 2. Relation to Existing Evaluation and the Capability Construct

miniF2F introduced a shared formal-mathematics benchmark spanning multiple proof assistants, drawing on competition and educational mathematics [1]. ProofNet supplies paired natural-language statements, natural-language proofs, and Lean statements for 371 undergraduate-level examples, making translation into formal specifications an explicit evaluation target [2]. These resources motivate complementary questions: can a system complete formal proofs, and can it correctly interpret informal mathematics? LEANBENCHMARK does not claim to replace either resource or establish a new difficulty ordering for their examples.

The mathlib project demonstrates the importance of reusable mathematical infrastructure and community-maintained abstractions [3]. LeanDojo emphasizes the practical role of interaction with a proof environment and premise retrieval [4]. These precedents imply that source-to-proof performance should not be reduced to the quality of a single generated text response. However, attributing success to individual capabilities requires interventions; a composite score alone cannot identify which internal skill a model possesses.

Source grounding is a separate evaluation concern. ALCE studies whether generated answers are supported by their citations [21]; a citation's presence does not itself establish that the associated claim follows from its source. Here, the analogous object is the mapping from a specific paper claim to a frozen formal target, rather than open-ended answer citation. Draft, Sketch, and Prove uses informal proofs to guide formal proof construction [22], motivating explicit disclosure of whether worked solutions are supplied. Neither precedent establishes that the present benchmark measures reading or reasoning independently. Lean 4 supplies the proof-programming infrastructure, not an endorsement of this evaluation design [23].

### 2.1 An Observable Workflow

The proposed evaluation records artifacts at each boundary. These artifacts make failures inspectable without treating private chain-of-thought as a required research output. Short plans, selected lemma names, tool calls, compiler diagnostics, and final proof files suffice; hidden reasoning traces are neither demanded nor assigned points.

| Capability under study | Observable artifact | Characteristic failure |
| --- | --- | --- |
| Paper reading | Claim locator and source-grounded notation map | Proves a nearby but different theorem |
| Mathematical specification | Definitions, assumptions, and target alignment | Drops a hypothesis or changes a domain |
| Lean programming | Proof body and dependency declarations | Code elaborates only in an altered environment |
| Library retrieval | Permitted lemma identifiers and retrieval log | Calls a disallowed direct solution |
| Debugging | Compiler feedback and successive proof hashes | Repeats an error without a valid repair |
| Agent planning | Budgeted tool sequence and subgoal milestones | Exhausts resources on irrelevant subgoals |

This is a proposed measurement model, not a demonstrated decomposition of intelligence or a list of fields already emitted by the software. The current solver records proof attempts, usage information, and diagnostics; it does not require a notation map, explicit lemma-retrieval trace, subagent plan, or model-authored specification. Reading can be bypassed when a source is memorized or the formal target suffices. Debugging can be unnecessary for an easy item. A strong retrieval system can compensate for weak theorem discovery. These dimensions remain workflow descriptors until controlled studies establish construct validity.

### 2.2 Two Complementary Tracks

The **source-to-locked-target track**, implemented in `leanbenchmark/engine.py`, supplies available source text and an immutable formal interface, including the proposition to prove. The solver must return only a tactic proof beginning with `by`. Local `have` and `let` constructs support auxiliary reasoning within that proof; top-level definitions, imports, new modules, and arbitrary repository edits are outside the interface. Interpretation, representation use, proof construction, and debugging may contribute to success, but target-only solutions can bypass document reading. This is not an evaluation of unconstrained theorem-statement translation or full repository-level agentic formalization.

The **specification-then-proof track** hides the reference formal statement from the solving model initially. A submitted specification is checked against the source and a curator-held target; an approved specification is frozen before proof search begins. Merely checking that two propositions are logically equivalent after granting both proofs is uninformative. Equivalence must instead respect independently authorized definitions and hypotheses, using restricted structural checks or explicit semantic review. This track is a proposed extension, not a claimed implemented capability.

The reference leaderboard should use one declared track. Mixing tracks in a single ranking would confound source interpretation with differences in information supplied to the model. Separate challenge reports can study end-to-end autoformalization without relaxing the core requirement that the final theorem be immutable when scored.

<!-- pagebreak -->

## 3. Tiering, Sampling, and Score Semantics

The filesystem names in the tier table are intentional compatibility requirements. Human-readable labels use *medium* and *xhigh*, but their physical directories remain `medim` and `xigh`. Case-sensitive deployments must preserve `Impossible`. Directory location expresses intended task difficulty, not an empirical psychometric finding.

| Tier | Required directory | Intended mathematical scope | Count | Points each | Maximum |
| --- | --- | --- | ---: | ---: | ---: |
| low | `Title/low` | Chinese university-entrance proof problems | 100 | 1 | 100 |
| medium | `Title/medim` | Undergraduate mathematics for non-mathematics majors | 60 | 3 | 180 |
| high | `Title/high` | Mathematics graduate-entrance examination level | 60 | 5 | 300 |
| xhigh | `Title/xigh` | Relatively accessible theorems from research papers | 20 | 10 | 200 |
| max | `Title/max` | Major results with verified, eligible Lean formalizations | 5 | 50 | 250 |
| Impossible | `Title/Impossible` | Extremely difficult, unresolved, or disputed research challenges | 1 | 200 | 200 |
| Total | Six strata | Full evaluation | 246 | - | 1230 |

Let `a_i` equal one only when all gates applicable to problem `i` are satisfied, and zero otherwise. Let `w_i` be its tier weight. The awarded score is `S = sum_i(w_i * a_i)`, and the full-suite percentage is `100 * S / 1230`. An accepted `max` proof contributes 50 points only once; repeated attempts are not additional questions. The primary report includes the six acceptance counts, raw points, QED-only counts, review-pending counts, and weighted percentage.

### 3.1 Complete Versus Provisional Evaluations

A ranked run must begin with an immutable manifest containing exactly the required counts of eligible, distinct items, sampled without replacement within each tier. It must not quietly resample around difficult failures, duplicate one problem to fill a tier, replace missing `max` items with elementary lemmas, or lower the denominator when the catalog is incomplete. A sampling seed is insufficient unless the candidate pool, ordering, random algorithm, and final selected IDs are also recorded.

If any tier lacks enough eligible items, full-suite launch fails with a per-tier deficit. An explicitly requested exploratory run may use a smaller manifest, but is labeled **partial, unranked**. It displays completed-item points and coverage separately. If expressed on the standard scale, its denominator remains 1230 and missing slots are disclosed; that number is not presented as a comparable final benchmark score.

Pending reviews do not grant points. A fully populated run awaiting review displays awarded points as a lower bound and the additional points that could be awarded if pending submissions pass. Infrastructure failures are separately identified and handled under a preregistered retry policy. They are not silently reclassified as model failures, nor used to introduce unlimited retries.

### 3.2 Interpretation of the Weights

The weights encode the human-origin protocol's valuation of demanding research problems, not measured task discrimination. The six highest-tier slots carry 450 of 1230 points, approximately 36.6 percent of the total. One `Impossible` result can therefore change rankings substantially. Reporting only a scalar would hide this concentration. Per-tier results, unweighted acceptance, cost, and sensitivity to alternative weights are necessary secondary analyses; alternative weights must not replace the official score after results are observed.

<!-- pagebreak -->

## 4. Source Material and Fixed Research Challenges

### 4.1 Source-Aware Task Contracts

A task contract identifies the source, the requested claim, its formal target, allowed imports and assumptions, difficulty provenance, and scoring policy. Paper collections additionally identify document boundaries and cross-document dependencies. Worked solutions may be useful input when the objective is translation into Lean; in a theorem-discovery experiment they would instead be hidden reference material. The run manifest must declare whether a standard answer or an existing proof is visible to the solver.

Source records retain content hashes, bibliographic identifiers, version identifiers, page or section locators, retrieval time, and the applicable redistribution status. Extraction from an uploaded PDF is fallible: mathematical notation, two-column reading order, fonts, tables, and scanned pages can be misread. The original remains available to authorized reviewers alongside the extracted text. Low extraction confidence triggers correction or quarantine, not automatic publication of a task. Upload authorization does not imply permission to commit the document to a public repository.

arXiv distinguishes metadata access from rights in article content [7-9]. Discovery therefore stores identifiers and metadata first, then determines whether full-text downloading, model-provider transmission, and public redistribution are permitted for that item. API access and an open abstract are not blanket republication licenses. A public task may contain original task instructions and a source locator while omitting copyrighted paper text and reference solutions. Third-party documents are never automatically relicensed as repository content.

### 4.2 What Qualifies as a Fixed Advanced Task?

A `max` task requires positive evidence: a precisely named result, a pinned Lean project revision and toolchain, a verified corresponding theorem, and a disclosure of the trusted assumptions. An existing formal proof may be retained privately for validation, but its availability changes the contamination policy. A celebrated theorem's name is not a sufficient task specification; a supporting lemma does not inherit the difficulty of the whole result.

The polynomial Freiman-Ruzsa work illustrates the needed distinction between mathematical and formalization provenance. Gowers, Green, Manners, and Tao prove Marton's conjecture in characteristic two [10]; the PFR repository provides a separate Lean formalization project and describes its scope [11]. Broader bounded-torsion formulations must not be attributed to that particular paper without separate evidence. The benchmark must verify the exact proposition and revision it uses. Neither a repository badge nor an informal summary establishes that every formulation of the result is available in the benchmark's allowed environment.

Fermat's Last Theorem is a user-proposed example, with a public Lean formalization project providing a place to investigate scope and prerequisites [24]. This paper does not assert that a complete, policy-compliant artifact has been inspected. Its eligibility must be checked at the selected revision, as for any advanced result. Results formalized only in another proof assistant cannot be labeled Lean-verified without an independently checked translation. The current runner imports only its pinned Mathlib environment; an external project's existence does not make its definitions or dependencies available to that runner.

### 4.3 Difficult and Disputed Mathematics

Perelman's three preprints provide primary source material relevant to the Poincare/geometrization program [12-14]. Their existence is not evidence of a complete Lean formalization. An `Impossible` task must delimit an actual claim and its prerequisites; a citation to an entire research program does not create a runnable benchmark item.

For the ABC example, Mochizuki's published work and his own discussion should be recorded alongside the objections of Scholze and Stix [15-17]. These primary documents establish that a dispute was documented; this manuscript makes no claim to resolve its mathematics or survey its current consensus. A Lean proof with new controversial assumptions is not a proof of the original claim under the benchmark's foundations. Human and agent approvals cannot compensate for absent QED. An open challenge need not already possess a reference proof to be admitted to a declared open-problem track, but it must possess a reviewed, nonvacuous target, authorized prerequisites, and an executable verification policy. Ill-specified or disputed entries remain ineligible until these conditions hold. A target being well-formed is not evidence that it is true.

### 4.4 Present Corpus and Admission Status

The development inventory inspected on September 14, 2026 includes 100 parameterized seeds in `Title/low`, 60 in `Title/medim`, and 60 in `Title/high`. `Title/build_seeds.py` expands ten families per lower tier into these 220 original records across 30 declared families. `Title/build_references.py` adds six distinct curriculum-reference candidates per lower tier, covering induction, inequalities, series, calculus, linear algebra, group theory and analysis. Their metadata explicitly marks provisional calibration and discloses library-assisted proof shortcuts. The records are original AI-authored exercises and reference tactics, not copied examination questions; linked curricula provide scope context, not validated difficulty or licenses to redistribute their exercises.

Some seeds use short automation or direct library theorems, including determinant identities. They are useful infrastructure examples, but neither file counts nor successful reference compilation would establish 220 independent, difficulty-calibrated questions. Families should remain within one data split, and cross-tier structural overlap requires additional screening. Educational categories in Section 3 are intended design targets, not established properties of these seeds.

At the catalogue inspection on September 14, 2026, `Title/xigh` contains six paper-level candidate records, while `Title/max` contains nine fixed advanced candidates and `Title/Impossible` contains two. All begin with `full_eligible` false. Six `max` records contain proposed executable target/reference pairs; three external-project records require separate adapters. The Impossible records contain proposed full mathematical targets but no reference proofs. Citations, source inspection, and a well-typed proposition are not completed task admissions or proofs. This paper does not independently certify the records' mathematical or formalization-status claims.

No live database readiness, reference-proof pass count, or model score was measured for this paper. The source inventory alone therefore does not establish an eligible 246-task suite. Bootstrapping resets shipped records to candidates without live verification. The domain separates `ready` from `full_eligible`: proof validation can support a smoke run, whereas official sampling additionally requires explicit full eligibility. Curator confirmation remains an admission decision, not empirical difficulty validation.

<!-- pagebreak -->

## 5. Daily Refresh Without Uncontrolled Benchmark Drift

The original requirement describes generation below `high` but elsewhere groups `high` with the lower automatic tiers. This specification adopts an explicit interpretation: **low, medium, and high all receive daily generated candidates**. The schedule and corpus release metadata record this interpretation. Changing it later requires a protocol version, not a silent implementation choice.

### 5.1 Generated Educational Tasks

A scheduled job uses curated, licensed difficulty exemplars and a declared generator model to propose statements, solutions, and Lean targets. It records the generator model ID, prompt template hash, sampling parameters, reference IDs, requested tier, and date. Generation is a candidate-production process, not certification. A plausible natural-language solution is insufficient evidence of a valid or appropriately difficult problem.

Admission requires a stable source/target association, an independently checked witness proof where appropriate, an immutable final target, a license decision, duplicate screening, and a difficulty rationale. Tasks whose generated solution relies on unjustified claims are rejected or held for repair. Independent model review can help triage candidates, but it cannot substitute for formal checks or establish empirical educational difficulty.

Deduplication should examine exact hashes, normalized formal statements, and semantic near-duplicates. Renaming variables or substituting small constants does not necessarily yield an independent test question. Closely related descendants receive family IDs so train/test separation, sampling, and confidence intervals can respect their dependence. Generator identity is also a potential confound: a model may produce tasks that favor its own style. Cross-generator studies and curator audits are proposed controls.

### 5.2 Daily arXiv Discovery

For `xhigh`, the scheduler queries a configured mathematical scope, applies explicit sort and date parameters, stores versioned identifiers, and observes the API's documented access limits [7,8]. It follows pagination rather than treating the first response as an exhaustive daily corpus. A persistent cursor and idempotent candidate keys prevent duplicates after retries; a failed day is recorded instead of backfilled without disclosure.

New papers are **candidates in quarantine**, not automatically scored tasks. A curator or designated review process identifies a suitably bounded theorem, checks prerequisites and source permissions, assesses extraction quality, and establishes a formal interface. Abstract relevance alone cannot establish proof tractability. A paper may produce zero accepted tasks. Automated discovery does not guarantee twenty new usable research problems each day.

Admission review and post-submission review have different roles. Admission approves the task and source-to-target alignment before model evaluation. Submission review inspects the particular model artifact against the frozen contract. Reusing one favorable review for both would allow a defect in the task to certify its own solution.

### 5.3 Frozen Releases and Scheduled Operations

Daily jobs append candidate versions; they never mutate the tasks referenced by an existing run. Accepted candidates enter a new signed or otherwise tamper-evident release manifest with content digests and policy versions. A historical release remains reproducible even if a source is withdrawn, subject to lawful retention. Where retained documents cannot be redistributed, the public manifest explains the resulting reproducibility limitation.

The `max` and `Impossible` catalogs do not refresh automatically. Curated corrections, new formalization evidence, and disputed-status changes produce new versions with changelogs. For all tiers, an invalid discovered task is withdrawn in a subsequent release. An already reported score is marked affected or superseded; the affected slot is not quietly deleted from its denominator. Runs compared as a cohort must share the same release and review policy.

<!-- pagebreak -->

## 6. QED Is a Verification Contract, Not a String

Lean's kernel checks elaborated proof terms, but the full trust question includes the environment in which those terms are interpreted. Official documentation discusses the trusted computing base, validation of generated proofs, and assumptions used by proofs [5,6]. LEANBENCHMARK therefore defines QED operationally; seeing the word "QED," receiving exit code zero, or finding a theorem-shaped string in compiler output is not sufficient.

### 6.1 Immutable Target and Trusted Environment

Before solving, the protocol requires a trusted curator to fix the authorized definitions, imports, variables, hypotheses, and proposition. Its source, dependencies, and toolchain are pinned and hashed. In the present implementation, the statement is a closed Lean proposition, the import is `Mathlib`, and the solver supplies only the tactic proof body. Local `have` and `let` are permitted; a separate auxiliary module would require a future explicitly reviewed interface. The solver cannot legitimately replace the target, alter the import graph, weaken assumptions, introduce shadowing declarations, or modify the verification project.

The verifier checks the elaborated declaration against the trusted target in a fresh environment. Textual name equality is insufficient: names can be rebound or resolved differently, and a visually similar statement may elaborate to another type. Fresh trusted recompilation must ensure that the checked constant has the expected type with the intended definitions, not merely that a file with that name compiles.

The canonical failure is a submission that proves `True` while replacing the intended proposition. Another is a conditional theorem that assumes the desired conclusion. Both may be formally valid proofs, yet both violate the immutable contract. Auxiliary definitions also require scrutiny: encoding every difficult case as an empty type can make a weakened theorem vacuous.

### 6.2 Proof and Dependency Policy

All six tiers reject unfinished proofs, `sorry`/`sorryAx` dependencies, and unauthorized axioms. The policy concerns the final proof's transitive dependencies, not only its visible source text. A submission that invokes an imported lemma containing a prohibited assumption fails even when its own file contains no suspicious token. Approved classical foundations, such as the standard Lean principles used by the selected library, must be enumerated and reported rather than inaccurately described as "no axioms at all" [6].

Untrusted `unsafe` declarations, environment-changing commands, and evaluator mechanisms outside the declared trusted policy are prohibited. Kernel reduction tactics need not be banned merely for automating arithmetic, but a native-evaluation shortcut cannot be accepted simply because it is convenient: the evaluator must document its additional trust and either forbid it in the strict track or independently recheck the resulting artifact under the approved policy [5].

Lexical screening is useful for early rejection and understandable diagnostics. It is not a security proof. Comments, syntax extensions, indirect dependencies, and already compiled artifacts can invalidate a token-based inference. Dependency inspection and independent checking against the trusted target are required for a protocol-compliant gate. If the deployed verifier implements only a subset, its result is labeled a development check, not certified QED.

### 6.3 Evidence and Failure States

A verification record binds the submission hash, task hash, expected declaration, resulting type, dependency/axiom report, import manifest, toolchain/image digests, exit status, limits, and diagnostic digest. Compiler text cannot authenticate a result: the solver can print misleading output. Only the trusted runner writes the machine-readable verdict through an authenticated channel outside the solver's writable directory.

Distinct states identify malformed output, elaboration failure, target mismatch, trust-policy failure, resource exhaustion, infrastructure error, and verified QED. A timeout gives no proof. Cached results are reusable only when every verification input is identical and the cache itself is trusted. More permissive developer settings must never silently produce official acceptance.

<!-- pagebreak -->

## 7. Tier-Dependent Review and Award Decisions

Let `Q_i` denote successful QED, including target identity and the trust policy. Let `J_i` and `H_i` denote affirmative independent-agent and human decisions respectively. The award rule is:

| Tier | Acceptance rule | Meaning |
| --- | --- | --- |
| low, medium, high | `Q_i` | QED automatically awards the item's points |
| xhigh | `Q_i AND J_i` | QED plus independent agent approval |
| max, Impossible | `Q_i AND J_i AND H_i` | QED plus both agent and human approval |

These are conjunctions, not alternative routes. An impressive informal proof, a judge's confidence, or a human endorsement cannot waive QED. A verified lower-tier proof does not wait for optional post-submission reviews. Its source fidelity should already have been assessed during admission, and admission defects remain reportable.

### 7.1 Independent Agent Review

The review agent operates in a separate invocation with no access to the solver's private reasoning or credentials. It receives the source locators, permitted source content, frozen target and definitions, final proof, declared dependencies, verifier evidence, and a structured rubric. It checks that the artifact addresses the intended source claim; that supporting definitions are not vacuous substitutions; that unproved prerequisites have not been concealed; and that the run respected the declared reuse policy.

Its output includes an affirmative, negative, or abstaining decision, source-specific reasons, evidence locators, and uncertainty. Model ID, provider, prompt/rubric version, and review budget are recorded. An agent merely repeating "the compiler passed" does not fulfill the review purpose.

"Independent" means operational separation and a conflict policy, not a guarantee of statistically independent errors. Using a different model or provider can reduce some shared biases but does not establish correctness. Where only one model is available, a separate session is disclosed as weaker independence; official eligibility must follow the release's preregistered policy. Model judges are advisory on mathematical meaning and cannot enlarge Lean's trusted foundations.

### 7.2 Human Review and Disagreement

For the two highest tiers, a human reviewer examines the same evidence and has access to the original document where licensed. The review record identifies an authenticated reviewer account or privacy-preserving accountable identifier, a timestamp, the reviewed artifact hash, decision, and rationale. A frontend checkbox controlled by the solver is not human approval.

Negative or abstaining required reviews leave the submission unaccepted. An appeal follows a predefined adjudication procedure, with previous decisions retained; the system must not repeatedly query judges until one agrees. Changed proof artifacts invalidate prior reviews. Human approval is not a statement that all literature disputes have been settled: it is a decision under the specified benchmark contract, subordinate to the required formal evidence.

### 7.3 Review Reliability as a Research Variable

We propose blinded duplicate reviews on a stratified subset, seeded mismatch examples, and expert adjudication to measure disagreement and false acceptance. Controls should include a valid proof of the wrong proposition, a hidden extra assumption, an irrelevant source citation, and a policy-violating direct solution. These are proposed experiments, not reported measurements.

Review cost and latency belong in the evaluation report. Higher-tier gates may make the benchmark slower and less scalable than proof-only testing. That tradeoff is intentional but remains a hypothesis about better source fidelity. Public leaderboards should preserve review-pending status rather than present provisional QED counts as final accepted research results.

<!-- pagebreak -->

## 8. Reference Architecture and Adversarial Boundaries

The repository's target technical contract is a FastAPI application with SQLite persistence, a React configuration and review interface, and Docker packaging. The user supplies an OpenAI-compatible `base_url`, API key, and model ID; a named adapter may support another protocol. This is not a claim that every provider implements identical requests or semantics. Capability detection, unsupported-parameter handling, and precise recording of the request policy are required for meaningful comparisons.

### 8.1 Separate Services and Authority

The web service manages task metadata, releases, run state, provider connections, and authorized review actions. A separate Lean runner executes untrusted proof work in a restricted workspace with a pinned Lean/mathlib environment. The web container has **no Docker socket mount**. It cannot obtain host-container administration by forwarding arbitrary commands to a runner. Runner requests carry bounded proof artifacts and task identifiers, not user-selected shell commands or host paths.

The architectural separation is a design requirement, not proof of a secure deployment. Docker exposes controls such as filesystem, capability, and resource restrictions [18], but a shared-kernel container is not a universal hostile-code boundary. Public multi-tenant use needs a hardened execution service, patching, quotas, and, where warranted, stronger VM or comparable isolation. No penetration-test results are claimed here.

### 8.2 Command, Network, and File Injection

All LLM output, PDF text, paper instructions, archive paths, and provider error bodies are untrusted. A source document's instruction to reveal an API key is treated as quoted data, not an agent command. The solver's available tools are explicit and logged; it cannot change evaluator policy by writing a new configuration file.

Lean processes launch with fixed argument arrays, never through string-concatenated shell commands. Filenames are server-generated; path traversal, symlink escapes, archive expansion bombs, and oversized uploads are rejected. Builds use read-only trusted dependencies, a fresh writable workspace, and resource limits for time, memory, CPU, processes, output, and file size. Dependencies are resolved before untrusted execution; the proof job does not run a networked package installer.

The proof runner has no model-provider credentials and no outbound network by default. The provider connector belongs outside that sandbox. Configurable `base_url` values require an explicit trust policy because they can target internal services. A public deployment should restrict destinations and redirects and revalidate resolved addresses; a local deployment may deliberately permit a private endpoint, but must not silently inherit that exception in public mode.

### 8.3 Secrets, Reviews, and Durable State

API keys must not enter source control, task snapshots, proof files, browser persistent storage, analytics, exception traces, or ordinary logs. The UI masks keys after entry. The backend keeps them only as long as needed; persistence, if offered, requires explicit opt-in and a protected secret store. Redaction covers authorization headers, query strings, provider response bodies, and diagnostic traces. A test should send a canary secret through failure paths and verify its absence from collected logs.

Authentication and authorization protect configuration changes, uploads, run execution, and human approvals. A solver cannot impersonate a reviewer or edit past decisions. Review records and verification results reference immutable hashes, with append-only history rather than an overwriteable "passed" flag.

SQLite can support a single-host deployment when transactions, worker coordination, and retry semantics are explicit. Idempotent job IDs prevent scheduler restarts from multiplying tasks or model charges. Scaling, fairness between users, backup recovery, and distributed worker leases require separate validation. The repository architecture should not be mistaken for evidence of high availability, audited security, or a production-scale service.

### 8.4 Inspected Implementation Versus Release Requirements

The following account is based on read-only inspection of `leanbenchmark/app.py` and `leanbenchmark/engine.py`, with supporting inspection of the domain, verifier, runner, store, and daily-job modules on September 14, 2026. It is static implementation evidence, not an execution report. The code is authoritative about current behavior; normative language elsewhere describes the intended research protocol. Docker builds, GitHub workflows, deployment availability, model calls, and Lean proof replay were not verified as part of this manuscript work.

**Curation and solver boundary.** The API accepts curator-supplied `formal_statement` and `reference_proof` fields. For advanced tasks, explicit curation can omit a reference proof and typecheck the target through the tautology `P -> P`; this checks that the supplied expression is a proposition, not that `P` has been proved. The solver then receives the fixed proposition and a problem description, source metadata, and up to 60,000 characters of linked source text. It returns a `by` proof. Failed checks append up to 16,000 characters of diagnostic text to the conversation. This is an iterative proof-programming loop, not a general agent with file editing, shell access, autonomous literature navigation, or multi-agent repository authoring.

**Sampling and partial runs.** `Engine.create` sorts ready pools by task ID, filters full-mode pools by `full_eligible`, uses Python's seeded sampling without replacement, and blocks a full run if a tier has too few eligible records. Explicit curation sets full eligibility only with approval and `difficulty_confirmed`; mere reference compilation does not establish it. The engine stores selected task snapshots and their combined digest. Full runs use 1230 as the maximum; `smoke` runs instead store the selected subset's point maximum and set `comparable` to false. A subset-normalized smoke percentage must not be called the official percentage. The current `comparable` flag reflects requested full mode, not an independent certificate that all scientific admission, permission, and reproducibility conditions have been met.

**Verification.** The runner constructs a trusted source wrapper around the proposition and tactic body. It uses lexical restrictions, compiles with Lean, and parses `#print axioms benchmark_target`; the allowlist is `propext`, `Classical.choice`, and `Quot.sound`. It rejects additional reported axioms. This is stronger than searching for a success token alone, but the code does not produce a separate serialized expected-type comparison, complete allowed-theorem dependency report, or independently audited verifier attestation. Its `kernel_passed` field denotes the implemented compilation-and-axiom check, not proof that every requirement in Section 6 has been met. In particular, ordinary theorem reuse can leave the axiom set unchanged.

**Review and authority.** Upper-tier runs require a reviewer whose endpoint/model pair differs from the solver's pair. A structured approval requires source-scope agreement, no detected vacuity, and a reason. The pair check prevents literal self-configuration, not shared training, provider identity, or correlated errors. Human review is restricted to kernel-passing `max` and `impossible` items after agent approval, binds a proof digest, and refuses a second decision through that endpoint. However, reviewer names are request fields, and access control is an optional shared administrative token. This does not supply role-separated, independently authenticated reviewer identities. The reviewer reports a `reference_shortcut` field, but that field is not itself an acceptance veto, consistent with the declared library-assisted regime.

Agent-review history is retained, and the retry endpoint permits outstanding reviews after infrastructure failure rather than rerolling an existing approval or rejection. It requires the original endpoint/model pair. A finite review-retry budget and stronger reviewer identity guarantees are still protocol requirements; the endpoint alone does not establish them.

**Snapshots and source rights.** Task records and linked source records, including stored extracted text, are frozen at run creation and hashed together. Excerpt metadata records the 60,000-character input cap; neither the solver nor reviewer should claim to have read omitted text. Uploads have separate raw-byte and extracted-text hashes, but the application is not a complete archive of original document bytes. Operators must retain authorized originals when exact byte replay is needed. Per-source licenses are metadata, not an enforced permission decision for downloading, provider transmission, or redistribution. Daily discovery can attempt PDF extraction and model-based task generation; it is not a comprehensively paginated, permissions-audited intake pipeline.

**Credentials and isolation.** Settings encrypt provider keys using Fernet and a local key file; the execution engine also captures settings in memory. Thus, a code comment about execution-memory credentials must not be read as a claim that the application never persists them. Protected opt-in storage and key-management review remain release requirements. The web service has no Docker socket mount in the inspected Compose file, but the separate runner does have the host Docker socket. The runner is therefore a privileged trusted component whose compromise could cross the container boundary. Configured sandbox restrictions are design evidence, not a completed security audit.

| Area | Present evidence | Remaining release condition |
| --- | --- | --- |
| Specification | Curated proposition supplied to solver | Independent source alignment and admission evidence |
| Proof interface | Tactic body with local `have`/`let` | No claim of arbitrary module or repository authoring |
| QED gate | Compilation, generated wrapper, reported axiom allowlist | Strong target/dependency attestations and adversarial validation |
| Run replay | Frozen task/source-text snapshots, combined digest and excerpt metadata | Original-byte archives, full permission manifests, complete prompt and budget provenance |
| Corpus | 220 development seeds, 18 curriculum references, six paper-level and eleven fixed advanced candidates | Difficulty calibration and sufficiently populated eligible strata |
| Reviews and rights | Structured decisions, license metadata, optional admin token | Independent identities, permissions enforcement, calibrated reviewers |

These are documented implementation gaps, not fixes made by this paper. The documentation does not change the backend's behavior.

<!-- pagebreak -->

## 9. Prospective Evaluation and Reproducibility

This section specifies studies to perform after an eligible catalog and compliant verifier are available. It reports no outcomes, success rates, cost measurements, or statistical significance. The unit of comparison is a frozen release and run policy, not the date on which a changing daily service happens to be queried.

### 9.1 Research Questions and Ablations

**H1: source grounding.** Original documents and source locators may improve fidelity relative to extracted statements alone, while increasing reading cost. Compare paired items with and without relevant source context, holding the target and proof budget fixed. Hidden-answer tasks must not accidentally include the answer in PDF appendices.

**H2: interactive repair.** Compiler feedback may improve acceptance under a fixed total resource budget. Compare a one-shot baseline, repeated non-interactive sampling, and an agent receiving diagnostics. Equal attempt counts do not imply equal inference budgets; report both tokens and tool time.

**H3: retrieval and reuse.** Permitted library retrieval may improve QED, while direct reference-proof access may inflate apparent reasoning performance. Compare restricted retrieval, normal library retrieval, and an explicitly open-resource track. These policies define different constructs and must not be pooled.

**H4: review fidelity.** Independent review may reduce acceptance of source/target mismatches at the cost of false rejection and latency. Test with curator-adjudicated submissions and planted defects. Do not infer judge reliability from agreement with its own generated labels.

**H5: corpus refresh.** New, independently admitted task families may reduce simple memorization while introducing generation and difficulty drift. Compare frozen historical releases and matched new families; report generator and source-year effects rather than assuming refresh improves validity.

For H1, include a target-only condition, a condition with the correctly aligned source, and a length-matched irrelevant-source control. A target-only success is not reading evidence; a source advantage requires a controlled contrast. For H2, include one-shot and repeated-sampling baselines under matched aggregate budgets, and distinguish first-attempt success from a successful diagnostic repair. For coding claims, observe valid proof construction under this interface rather than extrapolating to general software engineering. Every study should preregister its primary outcome, exclusions, retry rules, and review policy before invoking the compared models.

### 9.2 Controlled Budgets and Run Manifests

Every comparable run records source/corpus and task hashes, selected item IDs, sampling algorithm and seed, formal target hashes, toolchain and mathlib revisions, container digests, solver model and declared version, provider endpoint identity without secrets, generation settings, prompt versions, allowed tools, retrieval policy, and review identities/policies. Provider model names can remain stable while services change; record execution dates and any returned version metadata.

Budgets specify per-item and total limits for input/output tokens, model calls, wall time, Lean time, retries, parallel workers, and context size. All solver-side agents share the advertised budget; unlimited subagents would otherwise be an unreported resource advantage. Reviewing and corpus generation have separate, disclosed budgets. Unsupported sampling seeds are labeled unsupported rather than represented as determinism.

### 9.3 Statistics and Reporting

Report weighted points together with all tier counts, QED-only outcomes, pending/negative reviews, failure categories, token usage, time, and estimated cost with dated price assumptions. Primary success is whether the allotted interaction budget produced one accepted artifact per item. Additional pass-at-k analyses are meaningful only under a separately specified sampling protocol.

Use paired item outcomes for model comparisons. Repeated runs expose stochastic variability; family-clustered, tier-stratified bootstrap analyses can explore uncertainty conditional on the sampled corpus. These procedures do not justify broad population claims for a fixed set of landmark theorems. In particular, a tier with one item cannot estimate the diversity of research mathematics. Publish per-item outcomes and sensitivity analyses rather than a spurious precise interval for universal mathematical ability.

A reproducibility bundle contains redacted request settings, proof artifacts, diagnostics, verifier attestations, review decisions, manifests, and runnable environment definitions, subject to source and provider restrictions. A replay verifies saved artifacts without consuming new model calls. Re-running the model is a different experiment and may not reproduce outputs even with the same nominal seed.

### 9.4 Minimum Release Bundle

The bundle should distinguish source-byte hashes, extracted-text hashes, target hashes, and generated-wrapper hashes rather than using one ambiguous content hash. Its manifest must document the exact hash input and canonicalization algorithm. The current domain helper hashes canonical JSON values, so its string digests are not interchangeable with raw UTF-8 file SHA-256 values. A task version must bind the original claim locator, authorized definitions, permitted import closure, reference-access policy, and all associated permission decisions.

The released runner configuration declares Lean `v4.33.1` and mathlib commit `0df444a360eaa60ab8c11dca51a86af692955474`. Earlier catalogue sources retain immutable citations to the historical 4.24 mathlib revision; those citations are provenance, not verification under the new execution environment. Record the resolved image digest and actual environment output from each completed verification. Code-declared pins alone do not prove a successful build. Pin the application revision, dependency locks, generator and solver prompts, sampling runtime, and rubric independently; an image tag and a seed alone are insufficient.

For restricted sources, publish permitted metadata, locators, hashes, and acquisition instructions instead of unauthorized document copies. Declare that outsiders may be unable to reconstruct the complete input. Permission to read, to send to a configured model provider, to retain privately, and to redistribute publicly are distinct decisions. Released proof artifacts and provenance records must be inspected for source excerpts, personal data, and secrets before publication. The manuscript and bibliography form a design artifact, not the missing benchmark release bundle.

<!-- pagebreak -->

## 10. Threats, Limitations, and Research Value

### 10.1 Contamination and Proxy Success

Public formalization projects make exact proof borrowing possible. A task that leaves its target theorem importable can collapse into a one-line application. Such a proof is mathematically valid but may fail to measure the intended capability. The present engine explicitly labels runs `proof_regime = "library-assisted"` and imports Mathlib. Some shipped references directly apply named library theorems. Results under this regime must be described as public-theorem-library-assisted proof construction, including retrieval and reuse, not independent discovery.

The proposed strict construction track would exclude the target theorem, aliases, and known direct reference solutions from the allowed environment while permitting preregistered background lemmas. It is not implemented merely by a lexical filter or an axiom audit. The public API also exposes reference proofs in task-detail records and run snapshots; omission of `reference_proof` from the solver prompt does not establish a secret held-out answer set. A hidden-reference experiment needs separate access controls and a reviewed data path. Strict, hidden-reference, and open-resource conditions must not be pooled as one leaderboard.

Dependency tracing detects some direct reuse, not all memorization or copied proof structure. Removing the named theorem does not remove its proof from model training. Source-date splits, private held-out families where lawful, near-duplicate analysis, and transparent reference-access policies can bound this threat but cannot certify absence of contamination. Strong scores should therefore be described as performance under a specified access policy, not proof of independent mathematical discovery.

### 10.2 Difficulty, Novelty, and Coverage

The tier labels reflect educational and research intentions, not validated intervals on a single difficulty axis. A short theorem can be hard to formalize because the library lacks infrastructure; a famous result can be easy to invoke. Authoritative scoring needs both a mathematical scope annotation and a formalization-burden annotation. Future calibration should collect expert judgments, proof dependencies, solving costs, and model response patterns without redefining tiers opportunistically.

Generated tasks risk invalid assumptions, boilerplate repetition, and generator-specific style. Daily discovery risks overrepresenting fashionable subfields, papers with convenient extraction, or statements that resemble existing Lean infrastructure. Fixed advanced tasks risk rewarding training exposure rather than generalization. These biases call for coverage reports and stable cohorts, not claims that a large candidate stream automatically produces a representative benchmark.

The `Impossible` name denotes a challenge category, not a theorem of impossibility or a prediction about future models. Hard research tasks can consume large budgets without yielding information beyond current infeasibility. A curated, incomplete catalog is preferable to falsely labeling weaker surrogate tasks as completed landmark results, but it means the official full-suite benchmark is not yet launchable. The protocol deliberately makes that limitation visible.

Specification formalization remains curated. Local auxiliary facts can be developed within a tactic proof, but new public declarations, reusable theorem modules, dependency migration, arbitrary repository maintenance, and autonomous definition design are not evaluated by the implemented solver interface. The current source-text truncation can also omit the relevant theorem or hypothesis. Such failures must be separated from mathematical inability in any future study.

### 10.3 Why the Design May Be Useful

The principal potential advantage is diagnostic breadth: the same attempt leaves evidence about document interpretation, formal specification, coding, retrieval, repair, and planning. A second is separation of failure classes, allowing a valid proof of an unintended proposition to be distinguished from a syntax error. A third is auditable scoring over frozen artifacts, with human attention concentrated on high-consequence claims.

These are hypotheses about research utility, not established superiority. Longer workflows increase variance, infrastructure cost, reviewer dependence, and potential attack surface. No comparison in this paper shows that the weighted score predicts mathematical research productivity, general coding ability, or trustworthy autonomous science. Such claims require independent evaluation and narrower, preregistered outcomes.

## 11. Conclusion, Provenance, and License

LEANBENCHMARK proposes a source-to-proof protocol whose strongest invariant is simple: no points without a valid proof of the authorized target under the declared trust policy. It combines a fixed 246-item, 1230-point suite with daily quarantined intake, fixed advanced challenges, and review gates proportional to the intended research burden. The next scientific steps are catalog admission, verifier adversarial testing, blinded review calibration, and preregistered model studies.

The human commissioning user supplied the idea and core protocol. OpenAI Codex implemented the code and drafted the manuscript; no human personal name, institutional affiliation, or independent endorsement is invented. This is an AI-drafted research design, not a peer-reviewed empirical result.

Original repository code is released under MIT in the repository license. Original manuscript text, figures if any, and original explanatory documentation are offered under CC BY 4.0 to the extent the contributors hold applicable rights [19,20]. Third-party papers, extracted text, source datasets, Lean projects, and dependencies retain their own terms. Neither license statement asserts rights in external material or resolves jurisdiction-dependent protection of AI-generated content.

## References

Primary sources checked on September 14, 2026. Moving documentation and project pages are provenance references, not pinned benchmark artifacts. Bibliography text is generated from `references.bib`.

[1] Kunhao Zheng; Jesse Michael Han; Stanislas Polu. 2022. *miniF2F: A Cross-System Benchmark for Formal Olympiad-Level Mathematics.* International Conference on Learning Representations. arXiv:2109.00110. [Primary source](https://arxiv.org/abs/2109.00110). Primary paper; accessed 2026-09-14.

[2] Zhangir Azerbayev; Bartosz Piotrowski; Hailey Schoelkopf; Edward W. Ayers; Dragomir Radev; Jeremy Avigad. 2023. *ProofNet: Autoformalizing and Formally Proving Undergraduate-Level Mathematics.* arXiv:2302.12433. [Primary source](https://arxiv.org/abs/2302.12433). Primary paper; accessed 2026-09-14.

[3] The mathlib Community. 2020. *The Lean Mathematical Library.* Proceedings of the 9th ACM SIGPLAN International Conference on Certified Programs and Proofs. pp. 367-381. DOI: 10.1145/3372885.3373824. arXiv:1910.09336. [Primary source](https://arxiv.org/abs/1910.09336). Primary paper; accessed 2026-09-14.

[4] Kaiyu Yang; Aidan M. Swope; Alex Gu; Rahul Chalamala; Peiyang Song; Shixing Yu; Saad Godil; Ryan Prenger; Anima Anandkumar. 2023. *LeanDojo: Theorem Proving with Retrieval-Augmented Language Models.* Advances in Neural Information Processing Systems. Vol. 36. arXiv:2306.15626. [Primary source](https://arxiv.org/abs/2306.15626). Primary paper; accessed 2026-09-14.

[5] Lean Language Reference contributors. n.d. *Validating a Lean Proof.* Official Lean Language Reference. [Primary source](https://lean-lang.org/doc/reference/latest/ValidatingProofs/). Living documentation, not a benchmark toolchain pin; accessed 2026-09-14.

[6] Theorem Proving in Lean 4 contributors. n.d. *Axioms and Computation.* Official Lean documentation. [Primary source](https://lean-lang.org/theorem_proving_in_lean4/axioms_and_computation.html). Accessed 2026-09-14.

[7] arXiv. n.d. *arXiv API User's Manual.* [Primary source](https://info.arxiv.org/help/api/user-manual.html). Official documentation; accessed 2026-09-14.

[8] arXiv. n.d. *Terms of Use for arXiv APIs.* [Primary source](https://info.arxiv.org/help/api/tou.html). Official access policy; accessed 2026-09-14.

[9] arXiv. n.d. *Licenses.* [Primary source](https://info.arxiv.org/help/license/index.html). Official source-rights information; accessed 2026-09-14.

[10] W. T. Gowers; Ben Green; Freddie Manners; Terence Tao. 2023. *On a Conjecture of Marton.* arXiv:2311.05762. [Primary source](https://arxiv.org/abs/2311.05762). Characteristic-two result; accessed 2026-09-14.

[11] PFR formalization contributors. n.d. *The Polynomial Freiman-Ruzsa Conjecture.* Lean formalization project, teorth/pfr. [Primary source](https://github.com/teorth/pfr). Project provenance only; no task artifact certified here; accessed 2026-09-14.

[12] Grisha Perelman. 2002. *The Entropy Formula for the Ricci Flow and Its Geometric Applications.* arXiv:math/0211159. [Primary source](https://arxiv.org/abs/math/0211159). Primary preprint; accessed 2026-09-14.

[13] Grisha Perelman. 2003. *Ricci Flow with Surgery on Three-Manifolds.* arXiv:math/0303109. [Primary source](https://arxiv.org/abs/math/0303109). Primary preprint; accessed 2026-09-14.

[14] Grisha Perelman. 2003. *Finite Extinction Time for the Solutions to the Ricci Flow on Certain Three-Manifolds.* arXiv:math/0307245. [Primary source](https://arxiv.org/abs/math/0307245). Primary preprint; accessed 2026-09-14.

[15] Shinichi Mochizuki. 2021. *Inter-universal Teichmuller Theory IV: Log-volume Computations and Set-theoretic Foundations.* Publications of the Research Institute for Mathematical Sciences. Vol. 57(1/2). pp. 627-723. DOI: 10.4171/PRIMS/57-1-2-4. [Primary source](https://www.kurims.kyoto-u.ac.jp/~motizuki/papers-english.html). Author's primary paper index; accessed 2026-09-14.

[16] Peter Scholze; Jakob Stix. 2018. *Why abc Is Still a Conjecture.* Authors' report, September 20 version. [Primary source](https://www.math.uni-bonn.de/people/scholze/WhyABCisStillaConjecture.pdf). Primary objection document; accessed 2026-09-14.

[17] Shinichi Mochizuki. 2018. *Report on Discussions, Held during the Period March 15-20, 2018, concerning Inter-universal Teichmuller Theory (IUTCH).* Author's report, linked from the author's discussion archive. [Primary source](https://www.kurims.kyoto-u.ac.jp/~motizuki/IUTch-discussions-2018-03.html). Includes the author's responses and linked discussion documents; accessed 2026-09-14.

[18] Docker, Inc. n.d. *Running Containers.* Official Docker Engine documentation. [Primary source](https://docs.docker.com/engine/containers/run/). Configuration reference, not a security audit; accessed 2026-09-14.

[19] Creative Commons. n.d. *Attribution 4.0 International (CC BY 4.0).* [Primary source](https://creativecommons.org/licenses/by/4.0/). Official license deed with legal-code link; accessed 2026-09-14.

[20] Open Source Initiative. n.d. *The MIT License.* [Primary source](https://opensource.org/license/mit). License text; accessed 2026-09-14.

[21] Tianyu Gao; Howard Yen; Jiatong Yu; Danqi Chen. 2023. *Enabling Large Language Models to Generate Text with Citations.* Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing. pp. 6465-6488. DOI: 10.18653/v1/2023.emnlp-main.398. [Primary source](https://aclanthology.org/2023.emnlp-main.398/). Primary source-grounding evaluation paper; accessed 2026-09-14.

[22] Albert Q. Jiang; Sean Welleck; Jin Peng Zhou; Wenda Li; Jiacheng Liu; Mateja Jamnik; Timothee Lacroix; Yuhuai Wu; Guillaume Lample. 2023. *Draft, Sketch, and Prove: Guiding Formal Theorem Provers with Informal Proofs.* International Conference on Learning Representations. arXiv:2210.12283. [Primary source](https://arxiv.org/abs/2210.12283). Primary paper; accessed 2026-09-14.

[23] Leonardo de Moura; Sebastian Ullrich. 2021. *The Lean 4 Theorem Prover and Programming Language.* Automated Deduction - CADE 28. Vol. 12699. pp. 625-635. DOI: 10.1007/978-3-030-79876-5_37. [Primary source](https://www.microsoft.com/en-us/research/publication/the-lean-4-theorem-prover-and-programming-language/). Author-affiliated primary publication page; accessed 2026-09-14.

[24] FLT formalization contributors. n.d. *Fermat's Last Theorem.* Lean formalization project, ImperialCollegeLondon/FLT. [Primary source](https://github.com/ImperialCollegeLondon/FLT). Project provenance only; no completeness or task eligibility claimed; accessed 2026-09-14.
