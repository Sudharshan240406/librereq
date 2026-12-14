import socket
import threading
import time
from urllib.parse import urlparse
import fitz
import uvicorn
from playwright.sync_api import sync_playwright

from app.main import app
from app.config import BASE_DIR

SAMPLE_PDF_PATH = BASE_DIR / "samples" / "3csesyll.pdf"
SCREENSHOTS_DIR = BASE_DIR.parent / "docs" / "screenshots"

DELAY_FETCH_SCRIPT = """
const origFetch = window.fetch;
window.fetch = async (...args) => {
  const url = typeof args[0] === 'string' ? args[0] : (args[0]?.url || '');
  if (url.includes('/api/process')) {
    await new Promise(r => setTimeout(r, 8000));
  }
  return origFetch(...args);
};
"""


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def attach_guards(page, allowed_netloc, console_errors, external_requests):
    def on_console(msg):
        if msg.type == "error":
            if "status of 422" in msg.text:
                return
            console_errors.append(msg.text)

    def on_pageerror(err):
        console_errors.append(str(err))

    def on_request(req):
        url = req.url
        if url.startswith("data:") or url.startswith("blob:"):
            return
        parsed = urlparse(url)
        if parsed.netloc != allowed_netloc:
            external_requests.append(url)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("request", on_request)


def capture_all():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    port = get_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    time.sleep(1.5)

    allowed_netloc = f"127.0.0.1:{port}"
    base_url = f"http://{allowed_netloc}"
    print(f"Server started at {base_url}")

    console_errors = []
    external_requests = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. UPLOAD & UPLOAD DRAG-OVER (1280x800 & 360x740)
        # -------------------------------------------------------------
        context_desktop = browser.new_context(viewport={"width": 1280, "height": 800})
        page_up_1280 = context_desktop.new_page()
        attach_guards(page_up_1280, allowed_netloc, console_errors, external_requests)
        page_up_1280.goto(f"{base_url}/", wait_until="networkidle")
        page_up_1280.wait_for_selector(".drop-tray")
        time.sleep(0.5)
        page_up_1280.screenshot(path=str(SCREENSHOTS_DIR / "upload-1280.png"))
        print("Captured upload-1280.png")

        page_up_1280.dispatch_event(".dropzone", "dragover")
        time.sleep(0.2)
        page_up_1280.screenshot(path=str(SCREENSHOTS_DIR / "upload-drag-over-1280.png"))
        print("Captured upload-drag-over-1280.png")

        context_mobile = browser.new_context(viewport={"width": 360, "height": 740})
        page_up_360 = context_mobile.new_page()
        attach_guards(page_up_360, allowed_netloc, console_errors, external_requests)
        page_up_360.goto(f"{base_url}/")
        page_up_360.wait_for_selector(".drop-tray")
        time.sleep(0.4)

        # Verify 360px layout constraints
        upload_card_box = page_up_360.locator(".upload-card").bounding_box()
        assert upload_card_box is not None and upload_card_box["y"] < 370, (
            f"Upload card starts too low on 360x740: y={upload_card_box}"
        )
        scroll_w = page_up_360.evaluate("() => document.documentElement.scrollWidth")
        inner_w = page_up_360.evaluate("() => window.innerWidth")
        assert scroll_w <= inner_w, f"Horizontal scroll at 360px: scrollWidth={scroll_w} > innerWidth={inner_w}"
        print(f"360px upload card y={upload_card_box['y']:.1f}px, scrollWidth={scroll_w} <= {inner_w}")

        page_up_360.screenshot(path=str(SCREENSHOTS_DIR / "upload-360.png"))
        print("Captured upload-360.png")

        page_up_360.dispatch_event(".dropzone", "dragover")
        time.sleep(0.2)
        page_up_360.screenshot(path=str(SCREENSHOTS_DIR / "upload-drag-over-360.png"))
        print("Captured upload-drag-over-360.png")

        # -------------------------------------------------------------
        # 2. PROCESSING & RESULT: Desktop 1280x800
        # -------------------------------------------------------------
        page_proc_1280 = context_desktop.new_page()
        attach_guards(page_proc_1280, allowed_netloc, console_errors, external_requests)
        page_proc_1280.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_1280.goto(f"{base_url}/")
        page_proc_1280.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))
        page_proc_1280.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(3.0)
        page_proc_1280.screenshot(path=str(SCREENSHOTS_DIR / "processing-1280.png"))
        print("Captured processing-1280.png")

        print("Waiting for desktop processing to resolve to result state...")
        page_proc_1280.locator("#result-section").wait_for(state="visible", timeout=60000)
        page_proc_1280.locator('[data-testid="preview-toggle-btn"]').click()
        page_proc_1280.locator('[data-testid="preview-table-container"]').wait_for(state="visible")
        time.sleep(0.4)
        page_proc_1280.screenshot(path=str(SCREENSHOTS_DIR / "result-1280.png"), full_page=True)
        print("Captured result-1280.png")

        # -------------------------------------------------------------
        # 3. PROCESSING & RESULT: Mobile 360x740
        # -------------------------------------------------------------
        page_proc_360 = context_mobile.new_page()
        attach_guards(page_proc_360, allowed_netloc, console_errors, external_requests)
        page_proc_360.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_360.goto(f"{base_url}/")
        page_proc_360.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))
        page_proc_360.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(3.0)
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "processing-360.png"))
        print("Captured processing-360.png")

        print("Waiting for mobile processing to resolve to result state...")
        page_proc_360.locator("#result-section").wait_for(state="visible", timeout=60000)
        page_proc_360.locator('[data-testid="preview-toggle-btn"]').click()
        page_proc_360.locator('[data-testid="preview-table-container"]').wait_for(state="visible")
        time.sleep(0.4)
        scroll_w_res = page_proc_360.evaluate("() => document.documentElement.scrollWidth")
        assert scroll_w_res <= inner_w, f"Horizontal scroll in result at 360px: {scroll_w_res} > {inner_w}"
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "result-360.png"), full_page=True)
        print("Captured result-360.png")

        # -------------------------------------------------------------
        # 4. PROCESSING WITH REDUCED MOTION (1280x800 & 360x740)
        # -------------------------------------------------------------
        context_reduced_1280 = browser.new_context(
            viewport={"width": 1280, "height": 800},
            reduced_motion="reduce"
        )
        page_proc_red_1280 = context_reduced_1280.new_page()
        attach_guards(page_proc_red_1280, allowed_netloc, console_errors, external_requests)
        page_proc_red_1280.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_red_1280.goto(f"{base_url}/", wait_until="networkidle")
        page_proc_red_1280.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))
        page_proc_red_1280.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(3.0)
        page_proc_red_1280.screenshot(path=str(SCREENSHOTS_DIR / "processing-reduced-motion-1280.png"))
        print("Captured processing-reduced-motion-1280.png")
        context_reduced_1280.close()

        context_reduced_360 = browser.new_context(
            viewport={"width": 360, "height": 740},
            reduced_motion="reduce"
        )
        page_proc_red_360 = context_reduced_360.new_page()
        attach_guards(page_proc_red_360, allowed_netloc, console_errors, external_requests)
        page_proc_red_360.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_red_360.goto(f"{base_url}/", wait_until="networkidle")
        page_proc_red_360.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))
        page_proc_red_360.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(3.0)
        page_proc_red_360.screenshot(path=str(SCREENSHOTS_DIR / "processing-reduced-motion-360.png"))
        print("Captured processing-reduced-motion-360.png")
        context_reduced_360.close()

        # -------------------------------------------------------------
        # 5. ERROR STATE (1280x800 & 360x740 using non-syllabus PDF)
        # -------------------------------------------------------------
        dummy_non_syllabus_pdf = BASE_DIR / "storage" / "check" / "non_syllabus_sample.pdf"
        dummy_non_syllabus_pdf.parent.mkdir(parents=True, exist_ok=True)
        doc = fitz.open()
        pg = doc.new_page()
        pg.insert_text(fitz.Point(72, 72), "Sample document without VTU syllabus headers.")
        doc.save(str(dummy_non_syllabus_pdf))
        doc.close()

        page_err_1280 = context_desktop.new_page()
        attach_guards(page_err_1280, allowed_netloc, console_errors, external_requests)
        page_err_1280.goto(f"{base_url}/")
        page_err_1280.locator("#syllabus-file").set_input_files(str(dummy_non_syllabus_pdf))
        page_err_1280.locator('[data-testid="try-again-btn"]').wait_for(state="visible", timeout=15000)
        time.sleep(0.4)
        page_err_1280.screenshot(path=str(SCREENSHOTS_DIR / "error-1280.png"))
        print("Captured error-1280.png")

        page_err_360 = context_mobile.new_page()
        attach_guards(page_err_360, allowed_netloc, console_errors, external_requests)
        page_err_360.goto(f"{base_url}/")
        page_err_360.locator("#syllabus-file").set_input_files(str(dummy_non_syllabus_pdf))
        page_err_360.locator('[data-testid="try-again-btn"]').wait_for(state="visible", timeout=15000)
        time.sleep(0.4)
        page_err_360.screenshot(path=str(SCREENSHOTS_DIR / "error-360.png"))
        print("Captured error-360.png")

        browser.close()

    server.should_exit = True
    server_thread.join(timeout=3)

    assert not console_errors, f"Browser console errors detected: {console_errors}"
    assert not external_requests, f"External network requests detected: {external_requests}"
    print("Verified 0 console errors and 0 external requests.")
    print("All screenshots successfully captured into docs/screenshots/")


if __name__ == "__main__":
    capture_all()
