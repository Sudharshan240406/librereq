import os
import socket
import threading
import time
from pathlib import Path
import fitz
import openpyxl
import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from app.main import app
from app.config import WATERMARK_TEXT, BASE_DIR

SAMPLE_PDF_PATH = BASE_DIR / "samples" / "3csesyll.pdf"
DOCS_PDF_PATH = BASE_DIR.parent / "docs" / "LibreReq_Phase1_Notes.pdf"


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def single_service_url():
    port = get_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    time.sleep(1.5)
    url = f"http://127.0.0.1:{port}"
    yield url

    server.should_exit = True
    thread.join(timeout=3)


def test_playwright_e2e_full_workflow(single_service_url, tmp_path):
    """
    Complete end-to-end autonomous Playwright test driving the real single-service UI:
    1. Upload valid VTU syllabus (3csesyll.pdf) -> PROCESSING -> RESULT
    2. Verify Excel download opens in openpyxl with continuous Sl No.
    3. Verify PDF download with watermark ON: opens with PyMuPDF, watermark on every page
    4. Toggle watermark OFF: download PDF, verify NO page has watermark
    5. Toggle watermark ON: download PDF, verify watermark on every page
    6. Verify collapsible preview table
    7. Reset to upload
    8. Test error flows:
       - .txt renamed .pdf -> friendly error screen -> Try again
       - Empty file -> friendly error screen -> Try again
       - Non-syllabus PDF -> friendly error screen -> Try again
    9. Test responsive layout at 360 px width and 1280 px width
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # Part A: Desktop 1280px Workflow
        # -------------------------------------------------------------
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            accept_downloads=True
        )
        page = context.new_page()

        # Step 1: Navigate to Root
        page.goto(f"{single_service_url}/")
        assert "LibreReq" in page.title()
        assert page.locator(".main-title").inner_text() == "LibreReq"
        assert "Upload a VTU syllabus PDF" in page.locator(".subtitle").inner_text()

        # Step 2: Upload 3csesyll.pdf
        file_input = page.locator("#syllabus-file")
        file_input.set_input_files(str(SAMPLE_PDF_PATH))

        # Wait for processing and then result screen
        result_title = page.locator(".result-container .main-title")
        result_title.wait_for(state="visible", timeout=60000)

        # Step 3: Check Result Summary Cards
        assert page.locator('[data-testid="summary-semester"]').inner_text() == "Sem V"
        assert page.locator('[data-testid="summary-courses"]').inner_text() == "9"
        assert page.locator('[data-testid="summary-books"]').inner_text() == "39"

        # Check calm yellow warnings box
        warnings_box = page.locator(".warnings-box")
        assert warnings_box.is_visible()
        assert "Please check these entries" in warnings_box.inner_text()

        # Step 4: Download Excel (.xlsx) and verify with openpyxl
        excel_btn = page.locator('[data-testid="download-excel-btn"]')
        with page.expect_download() as download_excel_info:
            excel_btn.click()
        excel_download = download_excel_info.value
        excel_path = tmp_path / "e2e_download.xlsx"
        excel_download.save_as(str(excel_path))

        wb = openpyxl.load_workbook(str(excel_path))
        ws = wb.active
        assert ws.cell(row=1, column=1).value is not None
        assert "K.S INSTITUTE OF TECHNOLOGY" in str(ws.cell(row=1, column=1).value)
        # Check that book rows exist (row 8 onwards)
        assert ws.cell(row=8, column=1).value == 1
        wb.close()

        # Step 5: Check Watermark Switch (ON by default)
        switch_btn = page.locator('[data-testid="watermark-switch"]')
        status_text = page.locator('[data-testid="watermark-status-text"]')
        pdf_btn = page.locator('[data-testid="download-pdf-btn"]')

        assert switch_btn.get_attribute("aria-checked") == "true"
        assert status_text.inner_text().strip() in ("On", "ON")
        assert "watermark=true" in pdf_btn.get_attribute("href")

        # Download PDF with watermark ON
        with page.expect_download() as download_pdf_on_info:
            pdf_btn.click()
        pdf_on_download = download_pdf_on_info.value
        pdf_on_path = tmp_path / "e2e_watermark_on.pdf"
        pdf_on_download.save_as(str(pdf_on_path))

        doc_on = fitz.open(str(pdf_on_path))
        assert len(doc_on) == 6
        for i, pg in enumerate(doc_on):
            assert WATERMARK_TEXT in pg.get_text(), f"Watermark missing on page {i+1} when switch is ON"
        doc_on.close()

        # Step 6: Toggle Watermark Switch OFF
        switch_btn.click()
        assert switch_btn.get_attribute("aria-checked") == "false"
        assert status_text.inner_text().strip() in ("Off", "OFF")
        assert "watermark=false" in pdf_btn.get_attribute("href")

        # Download PDF with watermark OFF
        with page.expect_download() as download_pdf_off_info:
            pdf_btn.click()
        pdf_off_download = download_pdf_off_info.value
        pdf_off_path = tmp_path / "e2e_watermark_off.pdf"
        pdf_off_download.save_as(str(pdf_off_path))

        doc_off = fitz.open(str(pdf_off_path))
        assert len(doc_off) == 6
        for i, pg in enumerate(doc_off):
            assert WATERMARK_TEXT not in pg.get_text(), f"Watermark found on page {i+1} when switch is OFF"
        doc_off.close()

        # Step 7: Toggle Watermark Switch ON again
        switch_btn.click()
        assert switch_btn.get_attribute("aria-checked") == "true"
        assert status_text.inner_text().strip() in ("On", "ON")
        assert "watermark=true" in pdf_btn.get_attribute("href")

        # Step 8: Test Collapsible Preview Table
        preview_btn = page.locator('[data-testid="preview-toggle-btn"]')
        preview_btn.click()
        preview_container = page.locator('[data-testid="preview-table-container"]')
        assert preview_container.is_visible()
        assert "BCS501" in preview_container.inner_text()
        assert "Software Engineering" in preview_container.inner_text()

        # Step 9: Reset back to Upload state
        reset_btn = page.locator('[data-testid="reset-btn"]')
        reset_btn.click()
        assert page.locator(".dropzone").is_visible()

        # -------------------------------------------------------------
        # Part B: Error Screens Verification
        # -------------------------------------------------------------
        # 1. Non-PDF (.txt renamed .pdf)
        corrupt_txt_pdf = tmp_path / "corrupt_notes.txt"
        corrupt_txt_pdf.write_text("Hello plain text not a pdf")
        file_input = page.locator("#syllabus-file")
        file_input.set_input_files(str(corrupt_txt_pdf))

        err_message = page.locator('[data-testid="error-message"]')
        err_message.wait_for(state="visible", timeout=10000)
        assert "not a valid PDF" in err_message.inner_text()
        page.locator('[data-testid="try-again-btn"]').click()

        # 2. Empty file (0 bytes)
        empty_pdf = tmp_path / "empty.pdf"
        empty_pdf.write_bytes(b"")
        file_input = page.locator("#syllabus-file")
        file_input.set_input_files(str(empty_pdf))

        err_message.wait_for(state="visible", timeout=10000)
        assert "empty (0 bytes)" in err_message.inner_text()
        page.locator('[data-testid="try-again-btn"]').click()

        # 3. Non-syllabus PDF (clean PDF without VTU course headers)
        dummy_non_syllabus_pdf = tmp_path / "generic_doc.pdf"
        dummy_doc = fitz.open()
        p_dummy = dummy_doc.new_page()
        p_dummy.insert_text(fitz.Point(100, 100), "This is a random document about cooking recipes.")
        dummy_doc.save(str(dummy_non_syllabus_pdf))
        dummy_doc.close()

        file_input = page.locator("#syllabus-file")
        file_input.set_input_files(str(dummy_non_syllabus_pdf))

        err_message.wait_for(state="visible", timeout=15000)
        assert "does not look like a VTU syllabus" in err_message.inner_text()
        page.locator('[data-testid="try-again-btn"]').click()

        # -------------------------------------------------------------
        # Part C: Responsive Layout at 360 px Mobile Width
        # -------------------------------------------------------------
        page.set_viewport_size({"width": 360, "height": 640})
        page.goto(f"{single_service_url}/")

        assert page.locator(".main-title").is_visible()
        assert page.locator(".dropzone").is_visible()
        # Verify no horizontal scrolling on body
        scroll_width = page.evaluate("() => document.body.scrollWidth")
        inner_width = page.evaluate("() => window.innerWidth")
        assert scroll_width <= inner_width + 10, f"Horizontal overflow at 360px: scrollWidth={scroll_width}, innerWidth={inner_width}"

        browser.close()
