from __future__ import annotations

import io
import zipfile
from pathlib import Path

from pypdf import PdfReader

MAX_UPLOAD = 20 * 1024 * 1024
MAX_TEXT = 300_000
TEXT_SUFFIXES = {".txt", ".md", ".tex", ".json", ".csv", ".toml", ".yaml", ".yml"}


def extract_document(filename: str, content: bytes, *, max_text: int | None = MAX_TEXT) -> str:
    if len(content) > MAX_UPLOAD:
        raise ValueError("Upload exceeds the 20 MiB limit")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported")
        if len(reader.pages) > 500:
            raise ValueError("PDFs are limited to 500 pages")
        chunks, size = [], 0
        for page in reader.pages:
            text = page.extract_text() or ""
            chunks.append(text)
            size += len(text)
            if max_text is not None and size >= max_text:
                break
        text = "\n\n".join(chunks)
    elif suffix in TEXT_SUFFIXES:
        text = content.decode("utf-8-sig", errors="replace")
    elif suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            files = [entry for entry in archive.infolist() if not entry.is_dir()]
            if len(files) > 50 or sum(f.file_size for f in files) > MAX_UPLOAD:
                raise ValueError("Collections are limited to 50 files and 20 MiB uncompressed")
            parts = []
            for entry in files:
                if Path(entry.filename).suffix.lower() not in TEXT_SUFFIXES | {".pdf"}:
                    raise ValueError(f"Unsupported collection file: {entry.filename}; no partial input accepted")
                # Never extract paths onto the filesystem.
                parts.append(f"DOCUMENT: {entry.filename}\n"
                             + extract_document(entry.filename, archive.read(entry), max_text=max_text))
            text = "\n\n".join(parts)
    else:
        raise ValueError("Supported sources: PDF, TXT, Markdown, TeX, JSON, CSV, ZIP collection")
    text = text.strip()
    if not text:
        raise ValueError("No readable text found. Scanned PDFs need OCR before upload.")
    return text if max_text is None else text[:max_text]
