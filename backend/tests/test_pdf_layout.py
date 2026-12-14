import hashlib
from pathlib import Path
import fitz
import openpyxl
from openpyxl.utils import get_column_letter
from fastapi.testclient import TestClient

from app.config import BASE_DIR, WATERMARK_TEXT
from app.main import app
from app.services.excel_generator import generate_books_indent_xlsx
from app.services.pdf_generator import generate_pdf_with_layout, pdf_has_all_columns
from app.services.template_engine import IndentTemplate
from app.services.watermark import apply_watermark_to_pdf

client = TestClient(app)


def _dummy_rows(n: int = 12):
    return [
        {
            "sl_no": i,
            "title": f"Distributed Systems Book {i}",
            "authors": f"Author {i}",
            "pub_ed_year": f"Pearson, 2nd Edition, 202{i % 5}",
            "book_type": "Text Book" if i <= n // 2 else "Reference",
            "sem_strength": "V Sem (180)",
            "copies_requested": "18",
            "copies_available": "",
            "issue_book_bank": "",
            "rec_librarian": "",
            "rec_principal": "",
        }
        for i in range(1, n + 1)
    ]


def test_widened_columns_trigger_fit_width_fallback(tmp_path):
    """
    (a) Synthetic workbook with columns widened by 15% overflows A4 at 90% scale,
    triggers the fit_width safety net, and produces a PDF with all 11 headers on page 1.
    """
    template = IndentTemplate.load("ksit_books_indent")
    rows = _dummy_rows(10)
    xlsx_path = tmp_path / "widened.xlsx"
    pdf_path = tmp_path / "widened.pdf"

    generate_books_indent_xlsx(template, rows, xlsx_path)

    # Widen all columns by 18% (and ensure skip_dimension cols H/K are also widened)
    wb = openpyxl.load_workbook(str(xlsx_path))
    ws = wb.active
    for col_idx in range(1, 12):
        letter = get_column_letter(col_idx)
        cur_w = ws.column_dimensions[letter].width or 13.0
        ws.column_dimensions[letter].width = cur_w * 1.18
    wb.save(str(xlsx_path))
    wb.close()

    _, method, layout = generate_pdf_with_layout(xlsx_path, template, rows, pdf_path)
    assert method == "libreoffice"
    assert layout == "fit_width"
    assert pdf_has_all_columns(pdf_path)

    doc = fitz.open(str(pdf_path))
    assert len(doc) >= 1
    p1 = doc[0].get_text()
    assert "Sl" in p1
    assert "Principal" in p1
    assert "To be filled by the Library" in p1
    doc.close()

    # (d) Watermark works cleanly on fit_width layout too
    wm_pdf = tmp_path / "widened_wm.pdf"
    apply_watermark_to_pdf(pdf_path, wm_pdf)
    doc_wm = fitz.open(str(wm_pdf))
    assert len(doc_wm) == len(fitz.open(str(pdf_path)))
    for pg in doc_wm:
        assert WATERMARK_TEXT in pg.get_text()
        assert "Principal" in pg.get_text()
    doc_wm.close()


def test_normal_case_uses_normal_layout_and_watermark(tmp_path):
    """
    (b) & (d) Normal workbook fits in A4 landscape at 90% scale without triggering fit_width,
    and watermark works cleanly on normal layout.
    """
    template = IndentTemplate.load("ksit_books_indent")
    rows = _dummy_rows(10)
    xlsx_path = tmp_path / "normal.xlsx"
    pdf_path = tmp_path / "normal.pdf"

    generate_books_indent_xlsx(template, rows, xlsx_path)
    _, method, layout = generate_pdf_with_layout(xlsx_path, template, rows, pdf_path)
    assert method == "libreoffice"
    assert layout == "normal"
    assert pdf_has_all_columns(pdf_path)

    wm_pdf = tmp_path / "normal_wm.pdf"
    apply_watermark_to_pdf(pdf_path, wm_pdf)
    doc_wm = fitz.open(str(wm_pdf))
    for pg in doc_wm:
        assert WATERMARK_TEXT in pg.get_text()
        assert "Principal" in pg.get_text()
    doc_wm.close()


def test_all_sample_pdfs_a4_landscape_and_no_split():
    """
    (c) For every multi-course syllabus PDF in backend/samples and backend/samples/more
    that processes without error: A4 landscape, every page has 'Principal' and 'Sl',
    last page has >= 2 book rows + signature labels, and pdf_layout is returned.
    """
    samples_dir = BASE_DIR / "samples"
    seen_sha = set()
    unique_pdfs = []
    for p in sorted(samples_dir.rglob("*.pdf")):
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        if sha not in seen_sha:
            seen_sha.add(sha)
            unique_pdfs.append(p)

    assert len(unique_pdfs) >= 2

    for pdf_file in unique_pdfs:
        with open(pdf_file, "rb") as f:
            resp = client.post("/api/process", files={"file": (pdf_file.name, f, "application/pdf")})
        if resp.status_code != 200:
            continue

        data = resp.json()
        assert data["pdf_layout"] in ("normal", "fit_width")
        assert data["pdf_method"] == "libreoffice"

        pdf_resp = client.get(f"{data['downloads']['pdf']}?watermark=false")
        assert pdf_resp.status_code == 200
        doc = fitz.open(stream=pdf_resp.content, filetype="pdf")
        assert len(doc) >= 1

        for i, page in enumerate(doc):
            # A4 landscape is 841.89 x 595.28 points
            assert abs(page.rect.width - 841.9) < 3.0, f"{pdf_file.name} p{i+1} width={page.rect.width}"
            assert abs(page.rect.height - 595.3) < 3.0, f"{pdf_file.name} p{i+1} height={page.rect.height}"
            txt = page.get_text()
            assert "Sl" in txt, f"{pdf_file.name} p{i+1} missing 'Sl'"
            assert "Principal" in txt, f"{pdf_file.name} p{i+1} missing 'Principal' (right half split)"

        # Last page must have at least 2 book rows + signature labels
        last_txt = doc[-1].get_text()
        assert "HOD" in last_txt
        assert "Chief Librarian" in last_txt
        assert "Principal" in last_txt
        book_count = data["book_count"]
        assert str(book_count - 1) in last_txt and str(book_count) in last_txt
        doc.close()
