import socket
import threading
import time
from pathlib import Path
import fitz
import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from app.main import app
from app.config import WATERMARK_TEXT, BASE_DIR

SAMPLE_PDF_PATH = BASE_DIR / "samples" / "3csesyll.pdf"


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server():
    port = get_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server to start up
    time.sleep(1.5)
    base_url = f"http://127.0.0.1:{port}"
    yield base_url

    server.should_exit = True
    thread.join(timeout=3)


def test_playwright_watermark_toggle_and_download(live_server, tmp_path):
    """
    Playwright end-to-end run:
    1. Upload 3csesyll.pdf and process it.
    2. Check the switch labelled 'KSIT watermark on PDF' is ON by default and displays 'On'.
    3. Toggle switch OFF:
       - Displays 'Off'.
       - Download link has ?watermark=false.
       - Download the PDF, check there is NO watermark text on any page.
    4. Toggle switch ON:
       - Displays 'On'.
       - Download link has ?watermark=true.
       - Download the PDF, check the watermark text is present on EVERY page.
    5. Test keyboard accessibility (Space / Enter toggles).
    6. Verify browser remembers choice in localStorage across reloads.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        # Step 1: Open the UI
        page.goto(f"{live_server}/")
        assert "LibreReq" in page.title()

        # Step 2: Upload 3csesyll.pdf
        file_input = page.locator("#syllabus-file")
        file_input.set_input_files(str(SAMPLE_PDF_PATH))

        # Check file-info is displayed
        assert page.locator("#file-name-display").inner_text() == "3csesyll.pdf"

        # Click Process Syllabus
        process_btn = page.locator("#process-btn")
        process_btn.click()

        # Wait for result section to appear (processing may take a few seconds)
        result_section = page.locator("#result-section")
        result_section.wait_for(state="visible", timeout=60000)

        # Step 3: Check initial watermark switch state
        switch_label = page.locator("#watermark-label")
        assert switch_label.inner_text() == "KSIT watermark on PDF"

        toggle_btn = page.locator("#watermark-toggle")
        status_text = page.locator("#watermark-status-text")

        # ON by default
        assert toggle_btn.get_attribute("aria-checked") == "true"
        assert status_text.inner_text().strip().upper() == "ON"

        pdf_link = page.locator("#download-pdf-link")
        assert "watermark=true" in pdf_link.get_attribute("href")

        # Step 4: Toggle switch OFF
        toggle_btn.click()
        assert toggle_btn.get_attribute("aria-checked") == "false"
        assert status_text.inner_text().strip().upper() == "OFF"
        assert "watermark=false" in pdf_link.get_attribute("href")

        # Download PDF with watermark=false
        with page.expect_download() as download_info:
            pdf_link.click()
        download_off = download_info.value
        path_off = tmp_path / "watermark_off.pdf"
        download_off.save_as(str(path_off))

        # Inspect downloaded PDF: NO watermark on ANY page
        doc_off = fitz.open(str(path_off))
        assert len(doc_off) == 6
        for i, pg in enumerate(doc_off):
            assert WATERMARK_TEXT not in pg.get_text(), f"Watermark found on page {i+1} when toggled OFF"
        doc_off.close()

        # Step 5: Toggle switch ON
        toggle_btn.click()
        assert toggle_btn.get_attribute("aria-checked") == "true"
        assert status_text.inner_text().strip().upper() == "ON"
        assert "watermark=true" in pdf_link.get_attribute("href")

        # Download PDF with watermark=true
        with page.expect_download() as download_info:
            pdf_link.click()
        download_on = download_info.value
        path_on = tmp_path / "watermark_on.pdf"
        download_on.save_as(str(path_on))

        # Inspect downloaded PDF: watermark present on EVERY page
        doc_on = fitz.open(str(path_on))
        assert len(doc_on) == 6
        for i, pg in enumerate(doc_on):
            assert WATERMARK_TEXT in pg.get_text(), f"Watermark missing on page {i+1} when toggled ON"
        doc_on.close()

        # Step 6: Test keyboard accessibility (Space / Enter)
        toggle_btn.focus()
        page.keyboard.press("Space")
        assert toggle_btn.get_attribute("aria-checked") == "false"
        assert status_text.inner_text().strip().upper() == "OFF"

        page.keyboard.press("Enter")
        assert toggle_btn.get_attribute("aria-checked") == "true"
        assert status_text.inner_text().strip().upper() == "ON"

        # Toggle to OFF and reload to test localStorage persistence
        page.keyboard.press("Space")
        assert toggle_btn.get_attribute("aria-checked") == "false"

        page.reload()
        # After reload, localStorage should keep it OFF
        reloaded_toggle = page.locator("#watermark-toggle")
        assert reloaded_toggle.get_attribute("aria-checked") == "false"
        assert page.locator("#watermark-status-text").inner_text().strip().upper() == "OFF"

        browser.close()
