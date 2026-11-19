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
        # 1. UPLOAD STATE
        # -------------------------------------------------------------
        page_1280 = browser.new_page(viewport={"width": 1280, "height": 800})
        page_1280.goto(f"{base_url}/")
        page_1280.wait_for_selector(".drop-tray")
        page_1280.screenshot(path=str(SCREENSHOTS_DIR / "upload-1280.png"))
        print("Captured upload-1280.png")

        page_360 = browser.new_page(viewport={"width": 360, "height": 640})
        page_360.goto(f"{base_url}/")
        page_360.wait_for_selector(".drop-tray")
        page_360.screenshot(path=str(SCREENSHOTS_DIR / "upload-360.png"))
        print("Captured upload-360.png")

        # -------------------------------------------------------------
        # 2. PROCESSING STATE (captured during real upload processing)
        # -------------------------------------------------------------
        # Upload valid sample PDF on desktop viewport
        page_proc = browser.new_page(viewport={"width": 1280, "height": 800})
        page_proc.goto(f"{base_url}/")
        file_input = page_proc.locator("#syllabus-file")
        file_input.set_input_files(str(SAMPLE_PDF_PATH))

        # Wait for processing container
        proc_container = page_proc.locator(".processing-container")
        proc_container.wait_for(state="visible", timeout=10000)
        time.sleep(0.5)  # allow book animation frame to render
        page_proc.screenshot(path=str(SCREENSHOTS_DIR / "processing-1280.png"))
        print("Captured processing-1280.png")

        # Also capture on mobile
        page_proc_360 = browser.new_page(viewport={"width": 360, "height": 640})
        page_proc_360.goto(f"{base_url}/")
        page_proc_360.locator("#syllabus-file").set_input_files(str(SAMPLE_PDF_PATH))
        page_proc_360.locator(".processing-container").wait_for(state="visible", timeout=10000)
        time.sleep(0.5)
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "processing-360.png"))
        print("Captured processing-360.png")

        # -------------------------------------------------------------
        # 3. RESULT STATE
        # -------------------------------------------------------------
        # Wait for page_proc to finish processing and reach result state
        page_proc.locator("#result-section").wait_for(state="visible", timeout=60000)
        # Open preview table for comprehensive screenshot
        page_proc.locator('[data-testid="preview-toggle-btn"]').click()
        page_proc.locator('[data-testid="preview-table-container"]').wait_for(state="visible")
        time.sleep(0.3)
        page_proc.screenshot(path=str(SCREENSHOTS_DIR / "result-1280.png"), full_page=True)
        print("Captured result-1280.png")

        # Mobile result screenshot
        page_proc_360.locator("#result-section").wait_for(state="visible", timeout=60000)
        page_proc_360.screenshot(path=str(SCREENSHOTS_DIR / "result-360.png"))
        print("Captured result-360.png")

        # -------------------------------------------------------------
        # 4. ERROR STATE
        # -------------------------------------------------------------
        page_err = browser.new_page(viewport={"width": 1280, "height": 800})
        page_err.goto(f"{base_url}/")
        # Upload a text file with .pdf extension to trigger invalid PDF error
        dummy_bad_file = BASE_DIR / "storage" / "check" / "invalid_syllabus.pdf"
        dummy_bad_file.parent.mkdir(parents=True, exist_ok=True)
        dummy_bad_file.write_text("Not a real PDF contents")
        page_err.locator("#syllabus-file").set_input_files(str(dummy_bad_file))
        page_err.locator('[data-testid="error-message"]').wait_for(state="visible", timeout=10000)
        page_err.screenshot(path=str(SCREENSHOTS_DIR / "error-1280.png"))
        print("Captured error-1280.png")

        page_err_360 = browser.new_page(viewport={"width": 360, "height": 640})
        page_err_360.goto(f"{base_url}/")
        page_err_360.locator("#syllabus-file").set_input_files(str(dummy_bad_file))
        page_err_360.locator('[data-testid="error-message"]').wait_for(state="visible", timeout=10000)
        page_err_360.screenshot(path=str(SCREENSHOTS_DIR / "error-360.png"))
        print("Captured error-360.png")

        browser.close()

    server.should_exit = True
    server_thread.join(timeout=3)
    print("All screenshots successfully captured into docs/screenshots/")


if __name__ == "__main__":
    capture_all()
