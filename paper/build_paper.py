"""Generate synchronized paper companions without importing the application."""

from __future__ import annotations

import argparse
import ast
import codecs
import hashlib
import html
import importlib.metadata
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "work" / "vendor"))

import latexcodec  # noqa: F401: registers the BibTeX text codec
from markdown_it import MarkdownIt
from pybtex.database import parse_file

MD = MarkdownIt("commonmark").enable("table")
DATE = "September 14, 2026"
CITATION = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]")
TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def ascii_text(value: str) -> str:
    value = codecs.decode(value, "ulatex").replace("{", "").replace("}", "")
    value = value.translate(str.maketrans({"\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'"}))
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()


def tex_escape(value: str) -> str:
    return "".join(TEX_ESCAPES.get(c, c) for c in value)


def citation_numbers(value: str) -> list[int]:
    numbers = []
    for group in value.split(","):
        bounds = [int(n.strip()) for n in group.split("-")]
        numbers.extend(range(bounds[0], bounds[-1] + 1))
    return numbers


def bibliography():
    database = parse_file(str(ROOT / "references.bib"))
    entries = sorted(database.entries.items())
    keys = {}
    paragraphs = []
    for number, (key, entry) in enumerate(entries, 1):
        assert key.startswith(f"r{number:02d}_"), "Bibliography numbering is not contiguous"
        keys[number] = key
        authors = []
        for person in entry.persons.get("author", []):
            names = person.first_names + person.middle_names + person.prelast_names + person.last_names
            authors.append(ascii_text(" ".join(names)))
        fields = entry.fields
        text = f"[{number}] " + "; ".join(authors).rstrip(".") + ". "
        text += fields.get("year", "n.d.").rstrip(".") + ". "
        text += "*" + ascii_text(fields["title"]) + ".* "
        venue = fields.get("booktitle", fields.get("journal", fields.get("howpublished", "")))
        if venue:
            text += ascii_text(venue) + ". "
        if "volume" in fields:
            text += "Vol. " + fields["volume"]
            if "number" in fields:
                text += "(" + fields["number"] + ")"
            text += ". "
        if "pages" in fields:
            text += "pp. " + fields["pages"].replace("--", "-") + ". "
        if "doi" in fields:
            text += "DOI: " + fields["doi"] + ". "
        if "eprint" in fields:
            text += "arXiv:" + fields["eprint"] + ". "
        text += f"[Primary source]({fields['url']}). "
        text += ascii_text(fields.get("note", ""))
        paragraphs.append(text.rstrip(". ") + ".")
    return keys, paragraphs


def inline_tex(children, keys):
    output = []
    for token in children or []:
        kind = token.type
        if kind == "text":
            cursor = 0
            for match in CITATION.finditer(token.content):
                output.append(tex_escape(token.content[cursor:match.start()]))
                output.append(r"\cite{" + ",".join(keys[n] for n in citation_numbers(match[1])) + "}")
                cursor = match.end()
            output.append(tex_escape(token.content[cursor:]))
        elif kind == "code_inline":
            code = tex_escape(token.content).replace("/", r"/\allowbreak{}")
            output.append(r"{\small\texttt{" + code + "}}")
        elif kind == "strong_open":
            output.append(r"\textbf{")
        elif kind == "em_open":
            output.append(r"\emph{")
        elif kind in ("strong_close", "em_close", "link_close"):
            output.append("}")
        elif kind == "link_open":
            output.append(r"\href{" + token.attrGet("href").replace("%", r"\%") + "}{")
        elif kind in ("softbreak", "hardbreak"):
            output.append(" ")
        else:
            raise ValueError(f"Unsupported inline TeX token: {kind}")
    return "".join(output)


def inline_pdf(children):
    output = []
    for token in children or []:
        kind = token.type
        if kind == "text":
            output.append(html.escape(token.content))
        elif kind == "code_inline":
            output.append('<font name="Courier" size="8.1">' + html.escape(token.content) + "</font>")
        elif kind == "strong_open":
            output.append("<b>")
        elif kind == "strong_close":
            output.append("</b>")
        elif kind == "em_open":
            output.append("<i>")
        elif kind == "em_close":
            output.append("</i>")
        elif kind == "link_open":
            output.append('<a color="#245b72" href="' + html.escape(token.attrGet("href"), quote=True) + '">')
        elif kind == "link_close":
            output.append("</a>")
        elif kind in ("softbreak", "hardbreak"):
            output.append(" ")
        else:
            raise ValueError(f"Unsupported inline PDF token: {kind}")
    return "".join(output)


def blocks(tokens):
    result = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.type in ("heading_open", "paragraph_open"):
            inline = tokens[index + 1]
            level = int(token.tag[1:]) if token.type == "heading_open" else 0
            result.append(("heading" if level else "paragraph", level, inline.children))
            index += 3
        elif token.type == "table_open":
            rows, row = [], []
            index += 1
            while tokens[index].type != "table_close":
                if tokens[index].type == "tr_open":
                    row = []
                elif tokens[index].type == "inline":
                    row.append(tokens[index].children)
                elif tokens[index].type == "tr_close":
                    rows.append(row)
                index += 1
            result.append(("table", 0, rows))
            index += 1
        elif token.type == "html_block":
            assert token.content.strip() == "<!-- pagebreak -->"
            index += 1  # Natural pagination avoids sparse pages in both companions.
        else:
            raise ValueError(f"Unsupported block token: {token.type}")
    return result


def table_fractions(rows):
    count = len(rows[0])
    if count == 6:
        return [0.105, 0.155, 0.435, 0.065, 0.12, 0.12]
    assert count == 3
    return [0.22, 0.34, 0.44]


def make_tex(content, keys):
    title = content[0][2][0].content
    preamble = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[margin=25mm]{geometry}
\usepackage{microtype}
\usepackage{array,longtable,booktabs}
\usepackage[numbers,sort&compress]{natbib}
\usepackage{xurl}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt}
\setlength{\emergencystretch}{4em}
\setlength{\tabcolsep}{3pt}
\renewcommand{\arraystretch}{1.2}
\hypersetup{pdftitle={LEANBENCHMARK: A Source-to-Proof Evaluation Protocol},
pdfauthor={Human-origin design; AI implementation and draft; see attribution}}
"""
    output = [
        "% Generated from LEANBENCHMARK.md and references.bib by build_paper.py.",
        "% Original manuscript: CC BY 4.0; external sources retain their terms.",
        preamble,
        r"\title{" + tex_escape(title) + "}",
        r"\author{Human-origin research design\\AI implementation and manuscript draft\\"
        r"\small See the explicit attribution below}",
        r"\date{" + DATE + r"\\Version 0.2}",
        r"\begin{document}",
        r"\maketitle",
    ]
    abstract = False
    for kind, level, value in content[1:]:
        if kind == "heading":
            heading = "".join(t.content for t in value)
            if abstract:
                output.append(r"\end{abstract}")
                abstract = False
            if heading == "Abstract":
                output.append(r"\begin{abstract}")
                abstract = True
            else:
                heading = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", heading)
                command = "section" if level == 2 else "subsection"
                output.append("\\" + command + "{" + tex_escape(heading) + "}")
        elif kind == "paragraph":
            output.append(inline_tex(value, keys) + "\n")
        elif kind == "table":
            fractions = table_fractions(value)
            padding = 6 * (len(fractions) - 1) / len(fractions)
            columns = "@{}" + "".join(
                r">{\raggedright\arraybackslash}p{\dimexpr"
                + f"{f:.4f}" + r"\textwidth-" + f"{padding:.4f}" + r"pt\relax}"
                for f in fractions
            ) + "@{}"
            output.extend([r"\begingroup\small", r"\begin{longtable}{" + columns + "}", r"\toprule"])
            for number, row in enumerate(value):
                output.append(" & ".join(inline_tex(cell, keys) for cell in row) + r" \\")
                if number == 0:
                    output.extend([r"\midrule", r"\endhead"])
            output.extend([r"\bottomrule", r"\end{longtable}", r"\endgroup"])
    if abstract:
        output.append(r"\end{abstract}")
    # Explicit order keeps the manuscript's reference numbers stable in BibTeX.
    output.extend([
        r"\bibliographystyle{unsrtnat}",
        r"\bibliography{references}",
        r"\end{document}",
    ])
    # BibTeX processes citations in aux order, so predeclare the numbered order.
    document = "\n".join(output) + "\n"
    document = document.replace(
        r"\begin{document}",
        r"\begin{document}" + "\n" + r"\nocite{" + ",".join(keys.values()) + "}",
        1,
    )
    return document


def make_pdf(content, references):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    body = ParagraphStyle(
        "Body", fontName="Times-Roman", fontSize=10.5, leading=14,
        spaceAfter=6.5, alignment=TA_JUSTIFY, splitLongWords=True,
        allowWidows=0, allowOrphans=0,
    )
    styles = {
        1: ParagraphStyle(
            "Title", parent=body, fontName="Times-Bold", fontSize=20,
            leading=23, alignment=TA_CENTER, spaceAfter=14, keepWithNext=True,
        ),
        2: ParagraphStyle(
            "Section", parent=body, fontName="Times-Bold", fontSize=13,
            leading=16, alignment=TA_LEFT, spaceBefore=13, spaceAfter=7,
            keepWithNext=True,
        ),
        3: ParagraphStyle(
            "Subsection", parent=body, fontName="Times-Bold", fontSize=11.3,
            leading=14.3, alignment=TA_LEFT, spaceBefore=10, spaceAfter=5,
            keepWithNext=True,
        ),
    }
    cell = ParagraphStyle(
        "Cell", parent=body, fontSize=8.7, leading=11.5,
        alignment=TA_LEFT, spaceAfter=0, allowWidows=1, allowOrphans=1,
    )
    reference = ParagraphStyle(
        "Reference", parent=body, fontSize=9.1, leading=12.2, alignment=TA_LEFT,
        leftIndent=21, firstLineIndent=-21, spaceAfter=8,
    )
    width, height = A4
    margin = 52
    story = []
    for kind, level, value in content:
        if kind == "heading":
            story.append(Paragraph(inline_pdf(value), styles[level]))
        elif kind == "paragraph":
            story.append(Paragraph(inline_pdf(value), body))
        elif kind == "table":
            fractions = table_fractions(value)
            data = [[Paragraph(inline_pdf(tokens), cell) for tokens in row] for row in value]
            table = Table(
                data, colWidths=[f * (width - 2 * margin) for f in fractions],
                repeatRows=1, hAlign="LEFT",
            )
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef0")),
                ("LINEABOVE", (0, 0), (-1, 0), 0.7, colors.HexColor("#40535a")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#40535a")),
                ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.HexColor("#40535a")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.extend([Spacer(1, 4), table, Spacer(1, 9)])
    story.extend([
        Paragraph("References", styles[2]),
        Paragraph(
            "Primary sources checked September 14, 2026. Moving documentation and project "
            "pages are provenance references, not pinned benchmark artifacts.", body,
        ),
    ])
    for paragraph in references:
        inline = MD.parseInline(paragraph)[0]
        story.append(Paragraph(inline_pdf(inline.children), reference))
    story.extend([
        Spacer(1, 8),
        HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#819098")),
        Spacer(1, 6),
        Paragraph(
            "Reading PDF rendered from the same Markdown and BibTeX sources as the LaTeX "
            "companion. This PDF is not evidence of a successful LaTeX compilation.", reference,
        ),
    ])

    def page_chrome(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#4d5a61"))
        canvas.drawString(margin, height - 30, "LEANBENCHMARK | Research Design | v0.2")
        canvas.drawRightString(width - margin, height - 30, DATE)
        canvas.line(margin, height - 36, width - margin, height - 36)
        canvas.drawString(margin, 28, "Human-origin idea; AI implementation and draft. Original text: CC BY 4.0.")
        canvas.drawRightString(width - margin, 28, str(doc.page))
        canvas.restoreState()

    document = SimpleDocTemplate(
        str(ROOT / "LEANBENCHMARK.pdf"), pagesize=A4,
        rightMargin=margin, leftMargin=margin, topMargin=51, bottomMargin=46,
        title="LEANBENCHMARK: A Source-to-Proof Evaluation Protocol for Language-Model Agents",
        author="Human-origin design; AI implementation and draft; see attribution",
        subject="Research design, not an empirical evaluation",
    )
    document.build(story, onFirstPage=page_chrome, onLaterPages=page_chrome)


def inspect_sources():
    repository = ROOT.parent
    paths = [
        "leanbenchmark/app.py", "leanbenchmark/engine.py", "leanbenchmark/domain.py",
        "leanbenchmark/verifier.py", "leanbenchmark/daily.py", "leanbenchmark/store.py",
        "runner/app.py", "Title/build_seeds.py", "lean/Dockerfile", "compose.yaml",
    ]
    source_hashes = {
        path: hashlib.sha256((repository / path).read_bytes()).hexdigest()
        for path in paths
    }
    tree = ast.parse((repository / "leanbenchmark/domain.py").read_text(encoding="utf-8-sig"))
    tiers = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "TIERS" for target in node.targets
        )
    )
    assert [v["quota"] for v in tiers.values()] == [100, 60, 60, 20, 5, 1]
    assert [v["points"] for v in tiers.values()] == [1, 3, 5, 10, 50, 200]
    assert sum(v["quota"] for v in tiers.values()) == 246
    assert sum(v["quota"] * v["points"] for v in tiers.values()) == 1230
    inventory = {}
    task_files = {}
    for tier, spec in tiers.items():
        records = []
        for path in sorted((repository / "Title" / spec["directory"]).glob("*.json")):
            task_files[str(path.relative_to(repository)).replace("\\", "/")] = hashlib.sha256(path.read_bytes()).hexdigest()
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            records.extend(value if isinstance(value, list) else [value])
        inventory[tier] = {
            "directory": spec["directory"], "records": len(records),
            "seed_records": sum(r.get("origin") == "seed" for r in records),
            "candidate_records": sum(r.get("status") == "candidate" for r in records),
            "nonempty_target_reference_pairs": sum(
                bool(r.get("formal_statement") and r.get("reference_proof")) for r in records
            ),
            "full_eligible_records": sum(bool(r.get("full_eligible")) for r in records),
        }
    return {
        "inspection_date": "2026-09-14",
        "method": "Read-only static inspection; raw-file SHA-256; no application imports or execution.",
        "backend_files": source_hashes,
        "local_task_inventory": inventory,
        "task_file_hashes": task_files,
        "not_verified": [
            "Docker builds or running services", "GitHub workflows", "Lean proof replay",
            "Live database readiness", "Model outcomes", "Source-permission compliance",
            "Security", "Independent review", "Difficulty calibration",
        ],
    }


def validate(body, tex, keys):
    cited = {n for match in CITATION.finditer(body) for n in citation_numbers(match[1])}
    assert cited == set(keys), f"Missing or unknown citations: {cited ^ set(keys)}"
    tex_cites = re.findall(r"\\cite\{([^}]+)\}", tex)
    assert {key for group in tex_cites for key in group.split(",")} == set(keys.values())
    assert "TODO" not in body and "TBD" not in body
    assert "220" in body and "1230" in body and "246" in body
    assert "have" in body and "let" in body and "library-assisted" in body
    assert "No model-comparison experiments" in body
    environment_stack = []
    for match in re.finditer(r"\\(begin|end)\{([^}]+)\}", tex):
        if match[1] == "begin":
            environment_stack.append(match[2])
        else:
            assert environment_stack.pop() == match[2], "Unbalanced LaTeX environments"
    assert not environment_stack
    return {
        "citation_count": len(keys), "all_citations_resolved": True,
        "latex_environment_balance": True, "latex_compilation": "not performed; no TeX engine installed",
        "manuscript_body_words": len(body.split()), "protocol_counts_checked_against_domain": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Also render the reading PDF using ReportLab")
    args = parser.parse_args()
    manuscript = ROOT / "LEANBENCHMARK.md"
    body = manuscript.read_text(encoding="utf-8").split("\n## References", 1)[0].rstrip()
    body = body.removesuffix("<!-- pagebreak -->").rstrip()
    keys, references = bibliography()
    content = blocks(MD.parse(body))
    tex = make_tex(content, keys)
    report = validate(body, tex, keys)
    source_inspection = inspect_sources()
    reference_text = (
        "\n\n## References\n\nPrimary sources checked on September 14, 2026. "
        "Moving documentation and project pages are provenance references, not "
        "pinned benchmark artifacts. Bibliography text is generated from `references.bib`.\n\n"
        + "\n\n".join(references) + "\n"
    )
    manuscript.write_text(body + reference_text, encoding="utf-8", newline="\n")
    (ROOT / "LEANBENCHMARK.tex").write_text(tex, encoding="utf-8", newline="\n")
    if args.pdf:
        make_pdf(content, references)
        from pypdf import PdfReader
        reader = PdfReader(str(ROOT / "LEANBENCHMARK.pdf"))
        lengths = [len(page.extract_text()) for page in reader.pages]
        assert all(n > 150 for n in lengths), f"Unexpectedly empty PDF page: {lengths}"
        text = "\n".join(page.extract_text() for page in reader.pages)
        for phrase in ("1230", "246", "220", "Immutable", "library-assisted", "References"):
            assert phrase.lower() in text.lower(), f"Missing PDF content: {phrase}"
        report.update(pdf_pages=len(reader.pages), pdf_page_text_lengths=lengths)
    report["source_inspection"] = source_inspection
    report["versions"] = {
        package: importlib.metadata.version(package)
        for package in ("markdown-it-py", "pybtex", "reportlab", "pypdf")
    }
    report["output_sha256"] = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (manuscript, ROOT / "LEANBENCHMARK.tex", ROOT / "references.bib")
    }
    (ROOT / "BUILD_REPORT.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n",
    )
    print(json.dumps({k: v for k, v in report.items() if k != "source_inspection"}, indent=2))


if __name__ == "__main__":
    main()
