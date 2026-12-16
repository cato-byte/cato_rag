"""Read the text of a file."""

import csv
from pathlib import Path

from docx import Document
from pypdf import PdfReader


def read_text(path):
    """Return the text of a TXT, MD, CSV, PDF or DOCX file."""
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Unsupported file type. Use one of: {', '.join(READERS)}")

    text = reader(path).replace("\0", "")  # PostgreSQL refuses null characters
    if not text.strip():
        raise ValueError("No text found. A scanned PDF needs text recognition (OCR) first.")
    return text


def read_plain(path):
    data = path.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")  # older Windows files


def read_csv(path):
    rows = csv.reader(read_plain(path).splitlines())
    return "\n".join(" ".join(row) for row in rows)


def read_pdf(path):
    return "\n".join(page.extract_text() for page in PdfReader(path).pages)


def read_docx(path):
    document = Document(path)
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return "\n".join(paragraphs + cells)


READERS = {
    ".txt": read_plain,
    ".md": read_plain,
    ".csv": read_csv,
    ".pdf": read_pdf,
    ".docx": read_docx,
}
