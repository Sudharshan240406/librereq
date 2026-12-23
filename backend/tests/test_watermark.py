import os
import subprocess
import fitz
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.config import (
    WATERMARK_TEXT,
    STORAGE_DIR,
    WATERMARK_ENABLED_DEFAULT,
    LOGO_PATH,
    BASE_DIR
)
from app.services.watermark import apply_watermark_to_pdf

client = TestClient(app)
SAMPLE_PDF_PATH = BASE_DIR / "samples" / "3csesyll.pdf"
SAMPLE_EXCEL_PATH = BASE_DIR / "samples" / "Books_Indent__UG-2026_Odd__.xlsx"
COMPARE_SCRIPT_PATH = BASE_DIR / "scripts" / "compare_with_sample.py"


@pytest.fixture(scope="module")
def processed_syllabus():
    """Processes the sample syllabus once and returns the JSON response."""
    with open(SAMPLE_PDF_PATH, "rb") as f:
        resp = client.post(
            "/api/process",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "syllabus_id" in data
    assert data["watermark_default"] == WATERMARK_ENABLED_DEFAULT
    return data


def test_process_response_contains_watermark_default(processed_syllabus):
    """Verifies that /api/process returns watermark_default boolean."""
    assert "watermark_default" in processed_syllabus
    assert isinstance(processed_syllabus["watermark_default"], bool)
    assert processed_syllabus["watermark_default"] is True


def test_download_pdf_with_watermark_true(processed_syllabus):
    """
    With watermark=true:
    - Text of every page contains the watermark text.
    - Stored clean file in storage is never watermarked.
    - Page count matches clean PDF.
    - Last-page rule (at least 2 books + signature labels) still holds.
    - Table text is still extractable.
    """
    syllabus_id = processed_syllabus["syllabus_id"]
    resp = client.get(f"/api/download/{syllabus_id}/pdf?watermark=true")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"

    doc = fitz.open(stream=resp.content, filetype="pdf")
    assert len(doc) == 6, f"Expected 6 pages, got {len(doc)}"

    # Check watermark text is present on EVERY page
    for i, page in enumerate(doc):
        page_text = page.get_text()
        assert WATERMARK_TEXT in page_text, f"Watermark missing on page {i+1}"
        # Verify table text is still present/extractable
        if i == 0:
            assert "Computer Science" in page_text
            assert "Roger S. Pressman" in page_text

    # Check last page rule: at least 2 books + signature labels
    last_page_text = doc[-1].get_text()
    assert "38" in last_page_text, "Book 38 missing from last page"
    assert "39" in last_page_text, "Book 39 missing from last page"
    assert "HOD" in last_page_text, "HOD signature missing from last page"
    assert "Chief Librarian" in last_page_text, "Chief Librarian signature missing from last page"
    assert "Principal" in last_page_text, "Principal signature missing from last page"

    # Verify the stored source file is still CLEAN (no watermark)
    clean_stored_pdf = STORAGE_DIR / f"Books_Indent_{syllabus_id}.pdf"
    assert clean_stored_pdf.exists()
    doc_stored = fitz.open(str(clean_stored_pdf))
    for i, p in enumerate(doc_stored):
        assert WATERMARK_TEXT not in p.get_text(), f"Stored file must not be watermarked on page {i+1}"


def test_download_pdf_with_watermark_false(processed_syllabus):
    """
    With watermark=false:
    - No page contains the watermark text.
    - Page count matches clean PDF.
    - Last-page rule holds.
    - Table text is still extractable.
    """
    syllabus_id = processed_syllabus["syllabus_id"]
    resp = client.get(f"/api/download/{syllabus_id}/pdf?watermark=false")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"

    doc = fitz.open(stream=resp.content, filetype="pdf")
    assert len(doc) == 6

    # Verify NO page contains the watermark text
    for i, page in enumerate(doc):
        page_text = page.get_text()
        assert WATERMARK_TEXT not in page_text, f"Watermark found on page {i+1} when watermark=false"
        if i == 0:
            assert "Computer Science" in page_text

    # Last page rule check
    last_page_text = doc[-1].get_text()
    assert "38" in last_page_text
    assert "39" in last_page_text
    assert "HOD" in last_page_text
    assert "Chief Librarian" in last_page_text
    assert "Principal" in last_page_text


def test_download_pdf_default_watermark(processed_syllabus):
    """Omitting the ?watermark parameter defaults to WATERMARK_ENABLED_DEFAULT (true)."""
    syllabus_id = processed_syllabus["syllabus_id"]
    resp = client.get(f"/api/download/{syllabus_id}/pdf")
    assert resp.status_code == 200

    doc = fitz.open(stream=resp.content, filetype="pdf")
    assert len(doc) == 6
    for i, page in enumerate(doc):
        assert WATERMARK_TEXT in page.get_text(), f"Watermark missing on page {i+1} under default setting"


def test_optional_logo_handling(tmp_path):
    """
    Tests optional logo behavior:
    - >= 600 px wide: drawn centered without error.
    - < 600 px wide: skipped silently.
    - missing logo: skipped silently.
    """
    dummy_pdf = tmp_path / "dummy.pdf"
    doc = fitz.open()
    doc.new_page(width=792, height=612)
    doc.save(str(dummy_pdf))
    doc.close()

    # 1. Valid logo (600x600 px)
    large_logo = tmp_path / "large_logo.png"
    img_large = Image.new("RGBA", (650, 400), color=(10, 50, 120, 255))
    img_large.save(large_logo)

    out_pdf1 = tmp_path / "out_large.pdf"
    apply_watermark_to_pdf(dummy_pdf, out_pdf1, logo_path=large_logo)
    doc1 = fitz.open(str(out_pdf1))
    assert len(doc1) == 1
    assert WATERMARK_TEXT in doc1[0].get_text()
    doc1.close()

    # 2. Too small logo (< 600 px) -> skipped silently
    small_logo = tmp_path / "small_logo.png"
    img_small = Image.new("RGBA", (300, 200), color=(10, 50, 120, 255))
    img_small.save(small_logo)

    out_pdf2 = tmp_path / "out_small.pdf"
    apply_watermark_to_pdf(dummy_pdf, out_pdf2, logo_path=small_logo)
    doc2 = fitz.open(str(out_pdf2))
    assert len(doc2) == 1
    assert WATERMARK_TEXT in doc2[0].get_text()
    doc2.close()

    # 3. Non-existent logo -> skipped silently
    non_existent_logo = tmp_path / "missing.png"
    out_pdf3 = tmp_path / "out_missing.pdf"
    apply_watermark_to_pdf(dummy_pdf, out_pdf3, logo_path=non_existent_logo)
    doc3 = fitz.open(str(out_pdf3))
    assert len(doc3) == 1
    assert WATERMARK_TEXT in doc3[0].get_text()
    doc3.close()


def test_compare_with_sample_still_passes_on_excel(processed_syllabus, tmp_path):
    """
    Excel file is never watermarked and compare_with_sample.py still PASSES on it.
    """
    syllabus_id = processed_syllabus["syllabus_id"]
    resp = client.get(f"/api/download/{syllabus_id}/xlsx")
    assert resp.status_code == 200

    downloaded_xlsx = tmp_path / "downloaded.xlsx"
    with open(downloaded_xlsx, "wb") as f:
        f.write(resp.content)

    res = subprocess.run(
        ["python", str(COMPARE_SCRIPT_PATH), str(SAMPLE_EXCEL_PATH), str(downloaded_xlsx)],
        capture_output=True,
        text=True
    )
    assert res.returncode == 0, f"compare_with_sample failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    assert "PASS" in res.stdout


def test_watermark_preserves_metadata(tmp_path):
    """Watermarking preserves original PDF metadata."""
    meta = {"title": "Test Document", "author": "Test Author", "subject": "Test Subject"}
    input_pdf = tmp_path / "input.pdf"
    output_pdf = tmp_path / "output.pdf"
    doc = fitz.open()
    doc.set_metadata(meta)
    doc.new_page(width=612, height=792)
    doc.save(str(input_pdf))
    doc.close()

    apply_watermark_to_pdf(input_pdf, output_pdf)

    with fitz.open(str(output_pdf)) as out_doc:
        for key, value in meta.items():
            assert out_doc.metadata.get(key) == value


def test_watermark_custom_text(tmp_path):
    """Watermarking renders caller-supplied custom text."""
    input_pdf = tmp_path / "input.pdf"
    output_pdf = tmp_path / "output.pdf"
    doc = fitz.open()
    doc.new_page(width=612, height=792)
    doc.save(str(input_pdf))
    doc.close()

    apply_watermark_to_pdf(input_pdf, output_pdf, watermark_text="CONFIDENTIAL")

    with fitz.open(str(output_pdf)) as out_doc:
        assert len(out_doc) == 1
        assert "CONFIDENTIAL" in out_doc[0].get_text()
