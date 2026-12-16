import pytest
from docx import Document

from cato_rag.files import read_text


def test_reads_utf8_and_older_windows_files(tmp_path):
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        file = tmp_path / f"{encoding}.txt"
        file.write_bytes("café à Paris".encode(encoding))
        assert read_text(file) == "café à Paris"


def test_reads_csv_cells(tmp_path):
    file = tmp_path / "table.csv"
    file.write_text('name,city\nAna,"Cali, Colombia"\n', encoding="utf-8")
    assert read_text(file) == "name city\nAna Cali, Colombia"


def test_reads_word_paragraphs_and_tables(tmp_path):
    document = Document()
    document.add_paragraph("Hello")
    document.add_table(rows=1, cols=1).cell(0, 0).text = "cell"
    document.save(tmp_path / "file.docx")
    assert read_text(tmp_path / "file.docx") == "Hello\ncell"


def test_reads_pdf(tmp_path):
    file = tmp_path / "file.pdf"
    file.write_bytes(make_pdf("Hello vectors"))
    assert "Hello vectors" in read_text(file)


def test_refuses_empty_and_unknown_files(tmp_path):
    (tmp_path / "empty.txt").write_text("  ")
    with pytest.raises(ValueError, match="No text found"):
        read_text(tmp_path / "empty.txt")
    with pytest.raises(ValueError, match="Unsupported"):
        read_text(tmp_path / "image.png")


def make_pdf(text):
    """Build the smallest PDF that shows one line of text."""
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R"
        " /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = "%PDF-1.4\n", []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n{content}\nendobj\n"
    table = "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    pdf += f"xref\n0 6\n0000000000 65535 f \n{table}"
    start = pdf.index("xref")
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF"
    return pdf.encode()
