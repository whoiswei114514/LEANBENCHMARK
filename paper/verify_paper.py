"""Check generated PDF content and page geometry; prepare visual-review sheets."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "work" / "vendor"))

import pdfplumber
from markdown_it import MarkdownIt
from PIL import Image, ImageDraw


def normalized(text):
    return re.sub(r"\s+", "", text)


def main():
    markdown = (ROOT / "LEANBENCHMARK.md").read_text(encoding="utf-8")
    tokens = MarkdownIt("commonmark").enable("table").parse(markdown)
    paragraphs = []
    for index, token in enumerate(tokens):
        if token.type == "paragraph_open" and tokens[index + 1].type == "inline":
            inline = tokens[index + 1]
            if inline.content.startswith("[") or "Bibliography text is generated" in inline.content:
                continue
            paragraphs.append("".join(
                child.content if child.type in ("text", "code_inline") else " "
                for child in inline.children
            ))
    bounds = []
    fonts = set()
    with pdfplumber.open(ROOT / "LEANBENCHMARK.pdf") as pdf:
        # Exclude running headers/footers before checking paragraphs split across pages.
        text = normalized("\n".join(
            page.crop((0, 43, page.width, page.height - 42)).extract_text() or ""
            for page in pdf.pages
        ))
        for number, page in enumerate(pdf.pages, 1):
            for char in page.chars:
                fonts.add(char["fontname"])
                if char["text"].strip() and (
                    char["x0"] < 25 or char["x1"] > page.width - 25
                    or char["top"] < 12 or char["bottom"] > page.height - 12
                ):
                    bounds.append({"page": number, "text": char["text"], "x0": char["x0"], "x1": char["x1"]})
        pages = len(pdf.pages)
    missing = [paragraph[:100] for paragraph in paragraphs if normalized(paragraph) not in text]
    assert not bounds, f"Out-of-page text: {bounds}"
    assert not missing, f"Missing manuscript paragraphs: {missing}"
    assert "\ufffd" not in text and "\u25a0" not in text, "Missing-glyph marker in PDF"
    render = ROOT / "work" / "render"
    images = sorted(render.glob("page-*.png"))
    assert len(images) == pages, "Render every page of the current PDF with pdftoppm first"
    sheets = []
    for start in range(0, pages, 4):
        batch = images[start:start + 4]
        sheet = Image.new("RGB", (1320, 1930), "white")
        draw = ImageDraw.Draw(sheet)
        for offset, path in enumerate(batch):
            with Image.open(path) as source:
                thumbnail = source.convert("RGB")
                thumbnail.thumbnail((630, 905), Image.Resampling.LANCZOS)
            x = 15 + (offset % 2) * 660
            y = 32 + (offset // 2) * 965
            draw.text((x, y - 20), f"Page {start + offset + 1}", fill="black")
            sheet.paste(thumbnail, (x, y))
        output = render / f"contact-{start // 4 + 1:02d}.png"
        sheet.save(output)
        sheets.append(output.name)
    report = {
        "pdf_pages": pages,
        "manuscript_paragraphs_checked": len(paragraphs),
        "missing_paragraphs": missing,
        "out_of_page_characters": bounds,
        "fonts": sorted(fonts),
        "rendered_pages": len(images),
        "contact_sheets": sheets,
        "visual_review": "Contact sheets generated; human/agent image inspection must be recorded separately.",
        "pdf_sha256": hashlib.sha256((ROOT / "LEANBENCHMARK.pdf").read_bytes()).hexdigest(),
    }
    (ROOT / "work" / "PDF_CHECKS.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n",
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
