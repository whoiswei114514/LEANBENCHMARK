# LEANBENCHMARK Manuscript

This directory contains an English research-design manuscript, not an empirical evaluation report. It documents a human-proposed benchmark idea, AI implementation and drafting, the current backend's limited proof interface, and outstanding scientific release requirements.

## Files

- `LEANBENCHMARK.md`: editable English manuscript. Its reference section is generated from the bibliography.
- `LEANBENCHMARK.tex`: generated, complete LaTeX article with `\cite` commands and a BibTeX bibliography.
- `references.bib`: primary-source bibliography shared by both editions.
- `LEANBENCHMARK.pdf`: reading PDF rendered from the same Markdown and bibliography with ReportLab, not from a verified LaTeX compilation.
- `build_paper.py`: companion generator and static consistency checks. It reads the backend without importing or executing it.
- `verify_paper.py`: PDF paragraph-completeness and geometry checks; generates contact sheets from page renders.
- `BUILD_REPORT.json`: citation checks, output hashes, tool versions, read-only backend hashes, and the local source inventory.
- `LICENSE.md`: original manuscript/documentation licensing and attribution.
- `../docs/METHOD.md`: method contract with a Chinese summary.

No benchmark runs, model scores, live Lean reference checks, Docker builds, or GitHub verification are represented as completed by this paper. Code-file counts are inventory evidence only. Read the implementation-versus-protocol distinction in manuscript Section 8.4.

## Rebuild

Run from this directory. The script first looks for optional local dependencies under the ignored `work/vendor` directory, then uses the active Python environment.

```powershell
python -m pip install --target work/vendor markdown-it-py==4.0.0 mdurl==0.1.2 pybtex==0.26.1 latexcodec==3.0.1 reportlab pypdf pdfplumber Pillow
python -B build_paper.py --pdf
```

The checked build used the bundled Codex Python runtime for ReportLab and pypdf; exact versions are recorded in `BUILD_REPORT.json`. This helper regenerates the Markdown reference section and the LaTeX companion. Edit manuscript body text and `references.bib`, not the generated reference paragraphs or LaTeX. Reference keys have explicit numeric prefixes to keep Markdown and BibTeX numbering aligned.

For a PDF compiled from LaTeX, install a TeX distribution with the packages named in the preamble, then run:

```powershell
pdflatex -interaction=nonstopmode -halt-on-error LEANBENCHMARK.tex
bibtex LEANBENCHMARK
pdflatex -interaction=nonstopmode -halt-on-error LEANBENCHMARK.tex
pdflatex -interaction=nonstopmode -halt-on-error LEANBENCHMARK.tex
```

No TeX engine was available during this manuscript completion. Static source checks are not compilation verification. These commands overwrite the reading PDF with the typeset edition; render and inspect that new PDF before distributing it.

## Visual Verification

The reading PDF must be rendered with Poppler and its pages visually checked, in addition to text and citation validation.

```powershell
New-Item -ItemType Directory -Force work/render
pdftoppm -r 110 -png LEANBENCHMARK.pdf work/render/page
python -B verify_paper.py
pdfinfo LEANBENCHMARK.pdf
```

Generated dependencies, temporary files, page renders, and contact sheets belong in ignored `work/`. They are build support, not licensed third-party material incorporated into the manuscript.

## Scope and Rights

Only `paper/` and `docs/METHOD.md` were authored for this documentation task. Backend files were inspected read-only and their hashes recorded; other ongoing code, Docker, and GitHub work is outside this task.

Original code, including the build helper, is MIT under the repository license. Original manuscript and explanatory documentation are CC BY 4.0 to the extent applicable rights are held. Bibliographic facts and third-party documents, repositories, and software retain their own legal status and terms.
