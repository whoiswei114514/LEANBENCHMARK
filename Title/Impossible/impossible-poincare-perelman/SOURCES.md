# Poincare / Perelman Source Bundle

The input set contains all three original Perelman preprints together with the
full Kleiner-Lott notes and Morgan-Tian exposition. `task.json` records URLs,
roles, and downloaded SHA-256 values. The model receives every input document
in this directory, including every file in `papers/`.

Run `python -m scripts.fetch_sources --tier impossible` to retrieve local reading
copies. Third-party files without a verified redistribution license are not
included in the public Git repository. Missing required files invalidate the
bundle, rather than silently reducing it to one paper or an abstract.

This is the complete declared core proof set, not an assertion that every
historical prerequisite in geometric analysis is included. The mathematical
theorem is established; integration of a complete Lean proof is a separate
question and is not claimed by this candidate record.

PDF text extraction preserves all extracted pages but may lose typesetting,
diagrams, or formulas. Raw file hashes and page counts permit extraction audits.
