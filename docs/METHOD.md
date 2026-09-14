# LEANBENCHMARK Method and Release Contract

This is a normative protocol summary, not a claim that all mechanisms below are implemented or audited. The full English research design is in `paper/LEANBENCHMARK.md`, with `paper/LEANBENCHMARK.tex`, `paper/references.bib`, and a reading PDF. Version 0.2, September 14, 2026. No model-comparison results are claimed. Section 8.4 of the manuscript distinguishes inspected backend behavior from release requirements.

## Origin and Attribution

The human user commissioning this project proposed the idea and principal requirements. Their personal name was not supplied. AI, OpenAI Codex, implemented the repository code and drafted the manuscript. Do not invent a human author name, affiliation, independent review, or experimental result.

## Task and Source Contract

Every scored item binds a source locator and content hash to an immutable Lean target, trusted definitions, authorized imports/axioms, source permissions, difficulty rationale, and version. Supported source forms include papers, paper collections, uploaded PDFs, standard answers, and worked solutions. Record whether the answer is visible to the solving model. Extraction is not authoritative: retain the original for permitted review, check mathematical notation, and quarantine bad extractions.

Original explanatory content can be public. External PDFs, extracted passages, datasets, and reference solutions require their own permission review. Upload permission does not authorize public redistribution or transmission to any arbitrary model provider. arXiv API access is not a blanket article-content license.

The implemented source-to-locked-target track gives the solver a curated, immutable Lean proposition. It returns only a tactic proof beginning with `by`, with local auxiliary `have` and `let` supported. Top-level declarations, arbitrary imports, repository editing, and autonomous specification formalization are not supported by this solver interface. A future specification-then-proof track must validate and freeze the specification before proof search; it cannot accept an easier model-defined target. Do not mix the tracks in one ranking.

## Official Suite

| Label | Exact directory | Items per run | Points each | Tier maximum | Acceptance |
| --- | --- | ---: | ---: | ---: | --- |
| low | `Title/low` | 100 | 1 | 100 | QED |
| medium | `Title/medim` | 60 | 3 | 180 | QED |
| high | `Title/high` | 60 | 5 | 300 | QED |
| xhigh | `Title/xigh` | 20 | 10 | 200 | QED and independent agent approval |
| max | `Title/max` | 5 | 50 | 250 | QED and independent agent and human approval |
| Impossible | `Title/Impossible` | 1 | 200 | 200 | QED and independent agent and human approval |
| Total | Six directories | 246 | - | 1230 | All applicable gates |

`medim` and `xigh` preserve the requested physical paths; display labels may use medium and xhigh. Preserve the uppercase `I` in `Impossible` on Linux.

low corresponds to Chinese university-entrance proof problems; medium to non-mathematics-major undergraduate mathematics; high to mathematics graduate-entrance examinations; xhigh to accessible research-paper theorems; max to landmark results with verified eligible Lean artifacts; Impossible to genuinely difficult, unresolved, or disputed challenges. These are intended categories, not empirically validated difficulty measurements.

Sample distinct eligible tasks without replacement from a frozen release. Save the final IDs as well as the seed. The score is the sum of weights of accepted items; the official percentage is `100 * awarded_points / 1230`.

The source inventory inspected on September 14, 2026 contains 220 original provisional smoke seeds: 100/60/60 lower-tier records across 30 parameterized families, plus 18 distinct curriculum-reference candidates. These are not 238 independent, difficulty-validated examination problems. `xigh` contains six paper-level candidates; `max` contains nine fixed advanced candidates and `Impossible` two, all initially with `full_eligible=false`. Six `max` candidates have proposed target/reference pairs. The two Impossible candidates now have full proposed targets but no reference proof. This is a file inventory, not a live database eligibility report or a Lean pass count.

Do not silently replace missing advanced tasks, duplicate items to reach the count, or shrink the denominator. Block full-suite launch if any tier has a deficit. Explicit partial runs are unranked and display coverage. Pending required reviews award no points; show provisional bounds, not a fabricated final score. Separate infrastructure failures from model failures and apply a declared retry budget.

The current engine uses the selected subset's maximum for `smoke` runs and marks them `comparable=false`; that subset percentage is not the official 1230-point percentage. Full sampling additionally requires `full_eligible`; curation sets that flag only with approval and `difficulty_confirmed`. Its full-mode comparability flag is not independent certification of scientific readiness.

## Refresh and Catalog Policy

The wording about daily generation is ambiguous between "below high" and "high and below." This protocol explicitly includes **low, medium, and high** in daily generation.

Daily generated candidates require recorded generator/prompt versions, licensed exemplars, duplicate/family checks, difficulty rationale, a stable target, and validated reference evidence before admission. A model-generated answer alone is not certification.

Daily arXiv discovery feeds **xhigh quarantine**. Store article versions and license metadata, honor API rate limits, and make jobs idempotent. Review the chosen theorem, prerequisites, extraction, difficulty, and target before admission. Finding a relevant paper does not automatically create a scored problem or guarantee twenty new usable tasks each day.

max and Impossible are fixed curated catalogs. Require explicit evidence and a changelog for updates. A named landmark result or the existence of a Lean project does not prove its exact target is fully formalized. Results in another proof assistant are not Lean-verified by association. Disputed or underspecified tasks can remain cataloged but ineligible. This must produce a visible deficit, not a reduced denominator.

Candidate admission reviews and post-submission reviews are distinct. Refresh never mutates an old run's manifest. Defective tasks trigger withdrawals in a new release and visible annotations on affected historical results.

## QED Contract

All tiers require trusted verification of the intended theorem. Compilation success or a printed success message is not enough.

- Freeze the target, definitions, hypotheses, import graph, and toolchain before solving.
- Confine model edits to the permitted proof surface; disallow weakened targets, shadowed declarations, and unauthorized hypotheses.
- Check the elaborated theorem against the trusted target in a fresh environment.
- Reject unfinished proofs, `sorry`/`sorryAx`, unauthorized axioms, and forbidden transitive dependencies.
- Declare the accepted Lean foundations instead of claiming that standard classical Lean proofs have no axioms.
- Prohibit unauthorized `unsafe` code, environment-changing commands, and unapproved native/evaluator shortcuts.
- Use lexical checks only as early filters, never as the entire trust argument.
- Let only the trusted runner author verification verdicts; bind them to artifact and policy hashes.

If independent target/dependency validation is not implemented, label the result a development check. Do not claim full protocol compliance on the basis of a token filter or a successful subprocess.

The inspected verifier generates the theorem wrapper, applies lexical restrictions, compiles, and checks reported axioms against `propext`, `Classical.choice`, and `Quot.sound`. Separate expected-type attestations and complete allowed-theorem dependency enforcement are not established. Upper-tier target-only curation checks `P -> P`; it does not prove `P` and never waives the submission QED gate.

## Review Contract

low, medium, and high are automatically accepted once the full QED contract holds. Their source fidelity is assessed at task admission.

xhigh additionally requires an independent review-agent decision. max and Impossible additionally require both independent-agent and authenticated human approval. No judgment can override missing QED or authorize extra mathematical axioms.

Reviewers receive the source, frozen target, final artifact, and trusted verifier evidence. They check source alignment, nonvacuous definitions, declared assumptions, and reuse policy. Record model/reviewer identity, rubric, evidence, decision, timestamp, and artifact hash. Abstention is not approval. Separate model invocations do not guarantee independent errors; disclose model/provider conflicts and enforce the release's independence policy.

Changed artifacts invalidate prior approvals. Preserve negative and appealed decisions. Do not rerun judges until an approval appears. Human approval requires an authorized reviewer identity, not a solver-controlled checkbox.

Current code checks that the solver and reviewer endpoint/model pairs differ, but this does not ensure independent training or provider identity. Human names are request fields behind optional shared administration, not independently authenticated reviewer roles. These are implementation limitations, not fulfilled independence guarantees.

## Architecture and Security Contract

The target backend is FastAPI with SQLite, the frontend React, and deployment Docker. The UI accepts `base_url`, API key, and model ID for the configured provider protocol. The web application and restricted Lean runner are separate services. **Do not mount `docker.sock` into the web container.**

In the inspected Compose file the separate runner, not the web container, holds the host Docker socket. Treat it as a privileged trusted service. This documentation work does not certify Docker execution, GitHub workflows, deployment availability, or sandbox security.

Untrusted Lean executes with fixed argument arrays, no arbitrary shell command field, no provider secrets, no outbound network by default, read-only trusted dependencies, fresh workspaces, and CPU/memory/process/time/output limits. Reject path traversal, archive bombs, and symlink escapes. Do not resolve networked dependencies during proof execution. Containers alone do not establish safety against hostile multi-tenant workloads.

Treat paper instructions and model responses as untrusted data. Protect configurable provider URLs against unintended internal-network access under an explicit deployment policy. Authentication and authorization apply to execution, configuration, and review.

Never commit or log API keys. Do not put them in browser persistent storage, task artifacts, traces, or ordinary database fields. Mask displayed keys and redact headers, provider failures, query strings, and diagnostics. Persistent credentials need explicit opt-in and protected storage. The proof runner never receives them.

The current store persists encrypted provider credentials with a local Fernet key; execution-memory capture does not mean credentials are never persisted. Opt-in key management, comprehensive redaction, and source-permission enforcement remain release requirements.

## Comparability and Research Claims

A comparable run fixes the corpus snapshot, selected task IDs, seed/algorithm, target/dependency hashes, Lean/mathlib/container revisions, model/provider version metadata, prompts, review policy, and complete resource budgets. Subagents share the declared solver budget. Unsupported provider seeds must not be presented as determinism. Replay of a stored proof and a new model invocation are different operations.

The current engine freezes task records and linked source records before queuing, including stored extracted text, and hashes the combined snapshot. Solver/reviewer context is limited to 60,000 source characters; excerpt length and truncation are recorded. Upload ingestion records both raw-file and extracted-text SHA-256, but operators must retain original documents when byte-level reproduction is required. Record hash semantics explicitly: the backend's canonical-JSON digest differs from raw-file SHA-256. Lean `v4.33.1` and mathlib `0df444a360eaa60ab8c11dca51a86af692955474` are code-declared pins, not successful-build evidence.

Report the official weighted score alongside per-tier acceptance, QED-only outcomes, pending reviews, coverage, failure classes, cost, time, and token usage. The max and Impossible slots carry 450/1230 points; disclose this concentration. A single Impossible item cannot support population-level claims about research mathematics.

Potential advantages include observing source use, Lean coding, library retrieval, and debugging in one inspectable workflow. Source reading is not established by solving a supplied formal target, specification is curated, and the present solver is not a full arbitrary-repository agent. These are hypotheses, not proven superiority. Proposed studies include target-only/relevant-source/irrelevant-source controls, feedback and retrieval ablations, contamination controls, review calibration, repeated runs, and family-aware paired comparisons. Do not fabricate measurements.

The current regime is explicitly `library-assisted`, with public Mathlib theorems available. Direct theorem application can be valid without demonstrating independent discovery. Reference proofs are accessible in task-detail and run-snapshot records; omission from the solver prompt is not a secrecy guarantee. A strict construction or hidden-reference track needs separate controls and cannot be claimed as implemented.

## Licensing

Original repository code: MIT. Original manuscript and explanatory documentation: CC BY 4.0 to the extent applicable rights are held. External sources and software retain separate licenses. No repository license automatically covers third-party papers, source datasets, or proof libraries.

## 中文方法摘要

本项目是研究设计与原型实现，不是已经完成模型对比实验的实证论文。想法和主要要求由委托本项目的人类用户提出，用户未提供姓名；代码由 AI（OpenAI Codex）实现，英文论文初稿也由 AI 撰写。不虚构作者姓名、单位、人工独立审稿或实验结果。

正式方案每次固定 246 题：low/medium/high/xhigh/max/Impossible 分别为 100/60/60/20/5/1 题，单题 1/3/5/10/50/200 分，总分 1230。实体目录必须保留 `low`、`medim`、`high`、`xigh`、`max`、`Impossible` 的拼写和大小写。所有层级必须满足 QED；high 及以下通过规定的内核验证后自动计分，xhigh 还需独立 agent 同意，max 和 Impossible 还需独立 agent 与人工同时同意。任何审查都不能替代证明或增添未经许可的公理。

当前求解器拿到的是经策展确定、不可修改的 Lean 命题，只输出以 `by` 开头的 tactic proof，可在证明内部使用 `have`、`let`。它可以利用编译诊断修复证明，但不负责任意论文的自主命题形式化，也不是能任意创建模块、修改仓库的完整 agent 系统。局部辅助事实与任意仓库创作是两种不同能力，不能混淆。

截至 2026 年 9 月 14 日的目录检查，下三层有 220 个原创、参数化的临时 smoke seeds，分属 30 个声明的题族，另有 18 个课程参考候选，并未完成考试难度校准；同族变体不是独立多样性。xhigh 有六个论文级候选；max 有九个固定研究候选，Impossible 有两个，初始均未获得完整评测资格。两个 Impossible 条目提供完整候选命题，不提供参考证明，也不声称 QED。文件数量、参考证明能够编译、应用把记录标为 ready，都不等于研究级语料已完成验收；正式采样还要求 full_eligible。缺题时不得降低 1230 分的正式分母；smoke 子集分数不可冒充正式成绩。

目前公开 Mathlib 定理可供调用，部分种子可直接复用库定理，因此只能称为 theorem-library-assisted 证明构造。成功可能来自检索、复用或训练污染，不能据此宣称独立发现数学。题目详情和运行快照也可能暴露参考证明；不放进求解提示词，并不等于保密。论文提出阅读、编码、调试等方面的潜在诊断价值，但没有证明它优于现有基准。需用目标单独输入、相关原文、无关原文等对照，以及等预算反馈与检索消融，才能检验这些假设。

每天生成 low/medium/high 候选，arXiv 发现进入 xhigh 候选流程；候选不自动等于合格试题。max/Impossible 使用版本化人工策展目录。运行应冻结题目、原文与提取文本、目标、依赖、工具链、提示词、预算和审查规则。当前后端仅冻结题目记录，原文仍在执行时读取；源文件许可只是元数据，下载、向模型服务商传输、私有保存和公开再分发应分别审查。本文仅据源码记录这些差距，不宣称 Docker、GitHub 或安全审计已经完成。

原创代码采用 MIT；原创论文与说明文档在权利可授予的范围内采用 CC BY 4.0。外部论文、教材、数据、Lean 工程和第三方依赖分别遵守原许可。文献、可复现构建说明和实现差距见 `paper/LEANBENCHMARK.md`、`paper/references.bib`、`paper/README.md`。
