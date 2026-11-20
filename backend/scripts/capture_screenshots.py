import os
import socket
import threading
import time
from pathlib import Path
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
    console.log('Intercepted /api/process, delaying response by 8 seconds');
    await new Promise(r => setTimeout(r, 8000));
  }
  return origFetch(...args);
};
"""


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def capture_all():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    port = get_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    time.sleep(1.5)

    base_url = f"http://127.0.0.1:{port}"
    print(f"Server started at {base_url}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. UPLOAD STATE (Desktop 1280px & Mobile 360px)
        # -------------------------------------------------------------
        context_desktop = browser.new_context(viewport={"width": 1280, "height": 800})
        page_up_1280 = context_desktop.new_page()
        page_up_1280.goto(f"{base_url}/")
        page_up_1280.wait_for_selector(".drop-tray")
        time.sleep(0.5)
        page_up_1280.screenshot(path=str(SCREENSHOTS_DIR / "upload-1280.png"))
        print("Captured upload-1280.png")

        context_mobile = browser.new_context(viewport={"width": 360, "height": 640})
        page_up_360 = context_mobile.new_page()
        page_up_360.goto(f"{base_url}/")
        page_up_360.wait_for_selector(".drop-tray")
        time.sleep(0.5)
        page_up_360.screenshot(path=str(SCREENSHOTS_DIR / "upload-360.png"))
        print("Captured upload-360.png")

        # -------------------------------------------------------------
        # 2. PROCESSING STATE: Desktop 1280px (intercept and delay /api/process by 8s)
        # -------------------------------------------------------------
        page_proc_1280 = context_desktop.new_page()
        page_proc_1280.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_1280.goto(f"{base_url}/")
        page_proc_1280.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))

        # Wait for shelf loader to be visible
        page_proc_1280.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        # Capture after ~2.0s while shelf loader is actively visible with all 5 book spines
        time.sleep(2.0)
        page_proc_1280.screenshot(path=str(SCREENSHOTS_DIR / "processing-1280.png"))
        print("Captured processing-1280.png")

        # -------------------------------------------------------------
        # 3. PROCESSING STATE: Mobile 360px (intercept and delay /api/process by 8s)
        # -------------------------------------------------------------
        page_proc_360 = context_mobile.new_page()
        page_proc_360.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_360.goto(f"{base_url}/")
        page_proc_360.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))

        page_proc_360.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(2.0)
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "processing-360.png"))
        print("Captured processing-360.png")

        # -------------------------------------------------------------
        # 4. PROCESSING STATE: Mobile 360px with PREFERS-REDUCED-MOTION
        # -------------------------------------------------------------
        context_reduced = browser.new_context(
            viewport={"width": 360, "height": 640},
            reduced_motion="reduce"
        )
        page_proc_red = context_reduced.new_page()
        page_proc_red.add_init_script(DELAY_FETCH_SCRIPT)
        page_proc_red.goto(f"{base_url}/")
        page_proc_red.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))

        page_proc_red.locator(".shelf-loader-wrapper").wait_for(state="visible", timeout=10000)
        time.sleep(1.5)
        page_proc_red.screenshot(path=str(SCREENSHOTS_DIR / "processing-reduced-motion-360.png"))
        print("Captured processing-reduced-motion-360.png")

        # -------------------------------------------------------------
        # 5. RESULT STATE: Desktop 1280px & Mobile 360px
        # -------------------------------------------------------------
        # Wait for page_proc_1280 (which had the 8s delay + normal server processing) to reach result state
        print("Waiting for desktop processing to resolve to result state...")
        page_proc_1280.locator("#result-section").wait_for(state="visible", timeout=60000)
        # Open preview table for complete desktop catalogue view
        page_proc_1280.locator('[data-testid="preview-toggle-btn"]').click()
        page_proc_1280.locator('[data-testid="preview-table-container"]').wait_for(state="visible")
        time.sleep(0.5)
        page_proc_1280.screenshot(path=str(SCREENSHOTS_DIR / "result-1280.png"), full_page=True)
        print("Captured result-1280.png")

        print("Waiting for mobile processing to resolve to result state...")
        page_proc_360.locator("#result-section").wait_for(state="visible", timeout=60000)
        time.sleep(0.5)
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "result-360.png"))
        print("Captured result-360.png")

        # -------------------------------------------------------------
        # 6. ERROR STATE: Desktop 1280px & Mobile 360px
        # -------------------------------------------------------------
        dummy_bad_file = BASE_DIR / "storage" / "check" / "invalid_syllabus.pdf"
        dummy_bad_file.parent.mkdir(parents=True, exist_ok=True)
        dummy_bad_file.write_text("Not a real PDF contents")

        page_err_1280 = context_desktop.new_page()
        page_err_1280.goto(f"{base_url}/")
        page_err_1280.locator("#syllabus-file").set_input_files(str(dummy_bad_file))
        page_err_1280.locator('[data-testid="error-message"]').wait_for(state="visible", timeout=10000)
        time.sleep(0.5)
        page_err_1280.screenshot(path=str(SCREENSHOTS_DIR / "error-1280.png"))
        print("Captured error-1280.png")

        page_err_360 = context_mobile.new_page()
        page_err_360.goto(f"{base_url}/")
        page_err_360.locator("#syllabus-file").set_input_files(str(dummy_bad_file))
        page_err_360.locator('[data-testid="error-message"]').wait_for(state="visible", timeout=10000)
        time.sleep(0.5)
        page_err_360.screenshot(path=str(SCREENSHOTS_DIR / "error-360.png"))
        print("Captured error-360.png")

        browser.close()

    server.should_exit = True
    server_thread.join(timeout=3)
    print("All screenshots successfully captured into docs/screenshots/")


if __name__ == "__main__":
    capture_all()
