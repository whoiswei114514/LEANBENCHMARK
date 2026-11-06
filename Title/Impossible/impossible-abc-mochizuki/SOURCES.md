# IUT / abc Source Bundle

The input set contains all four IUT papers and primary discussion documents.
The exact URLs, roles and downloaded SHA-256 values are recorded in `task.json`.
The local `papers/` directory is included in model input in its entirety.
The evaluator does not send `task.json` or its verification receipts.

These are author-hosted reading copies, not a blanket grant to republish.
Run `python -m scripts.fetch_sources --tier impossible` to retrieve the set.
Missing required files invalidate the bundle; an abstract does not replace a
paper, and a provider context-window error does not authorize truncation.

The abc proof claim remains a disputed claim in this benchmark. The criticism
and replies are context for semantic review, not accepted extra axioms.
Publication, the authors' confidence, and a target's typechecking do not
constitute a Lean proof. The literature set is intentionally broad but does
not claim to include every prerequisite cited across IUT.

PDF text extraction preserves all extracted pages but may lose typesetting,
diagrams, or formulas. Raw file hashes and page counts permit extraction audits.
