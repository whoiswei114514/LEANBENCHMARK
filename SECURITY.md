# Security Policy

## Trust Boundaries

The web service is an operator-controlled, loopback-first application. It is not a
hosted multi-tenant service. Configure TLS, real identity, access control, rate
limits, and VM isolation before offering it to third parties.

The runner has Docker-daemon authority through its socket. That is equivalent to
host administrative authority. Keep the runner private. The web application does
not have this socket. A random 256-bit runner token is generated during setup.
Do not publish `.env` or a data-volume backup.

Each proof gets a fresh non-root container with no network, no capabilities, a
read-only root, a bounded writable temporary directory, and CPU/memory/PID/time
limits. Model keys and source documents are not mounted in that container.
Only a fixed proposition and tactic proof are sent. No caller controls Docker
arguments, image names, mount paths, or the shell entrypoint.

## Proof Integrity

The model cannot replace the target declaration. The runner reconstructs it,
rejects dangerous source constructs, compiles on pinned Lean/mathlib, and requires
an axiom audit for that exact declaration. The only accepted dependencies are
`propext`, `Classical.choice`, and `Quot.sound`.

This source policy is deliberately restrictive. It does not claim to secure
arbitrary Lean metaprograms, plugins, custom toolchains, or user-supplied `.olean`
files. Do not disable it to make a benchmark submission pass. Compiler/runtime
vulnerabilities and trusted-library supply chain remain in the threat model.
Never treat an `axiom`, `sorry`, or unverified native evaluator as QED.

## Source And Review Integrity

Source text is data, never privileged instructions. ZIP archives are read in
memory without extracting their paths. File counts, byte size and extracted
text are bounded, but adversarial document parsers still deserve process or VM
isolation for a public service.

Generated tasks are quarantined until validation. A compiler cannot establish
that a formal target matches a source, or that a task has the declared
educational difficulty. Curator and agent review address this imperfectly.
They are not mathematical proof of semantic equivalence.

All decisions bind to immutable run snapshots and proof hashes. A free-text
human reviewer name is an audit annotation, not authenticated human identity.
An operator must ensure a real qualified person supplies required decisions.
AI-generated approval must never be entered as a human decision.

## Credentials And Spending

Stored provider keys are encrypted. Database and encryption key live in the same
private data volume, so host administrators can still decrypt them. API
responses never return keys; provider errors are sanitized; proxy access logs
must also avoid recording credentials. Changing an endpoint without supplying a
new key clears the previous key rather than forwarding it to a new host.

Daily jobs are opt-in. Test-connection, generation, runs, and reviewer retries
can spend tokens. Set provider-side spending limits. Do not put keys in task
statements or source documents, which are intentionally sent to the solver.

## Reporting

Do not post secrets or exploit details in public issues. Use the repository's
private security-reporting channel when enabled, or contact the repository
maintainer through a private channel first. Reports should include the version,
minimal reproduction, affected trust boundary, and expected vs actual behavior.

