import json
import os
import time
from pathlib import Path
from unittest.mock import patch
import subprocess
import pytest
from fastapi.testclient import TestClient
import fitz

from app.main import app
from app.config import (
    CLASS_STRENGTH,
    MAX_UPLOAD_MB,
    WATERMARK_TEXT,
    WATERMARK_ENABLED_DEFAULT,
    TEMPLATE_DIR,
    BASE_DIR
)
from app.services.cleanup import cleanup_old_files
from app.services.pdf_generator import (
    generate_pdf,
    convert_xlsx_with_libreoffice,
    is_libreoffice_available
)
from app.services.template_engine import IndentTemplate

client = TestClient(app)
SAMPLE_XLSX_PATH = BASE_DIR / "storage" / "check" / "Books_Indent_generated.xlsx"
SAMPLE_JSON_TEMPLATE = TEMPLATE_DIR / "ksit_books_indent.json"


def test_health_endpoint_fields():
    """Verifies that GET /health returns status, libreoffice bool, and templates list."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert "libreoffice" in data
    assert isinstance(data["libreoffice"], bool)
    assert "templates" in data
    assert isinstance(data["templates"], list)
    assert "ksit_books_indent.json" in data["templates"]


def test_cleanup_job_deletes_expired_files(tmp_path):
    """
    Verifies that cleanup_old_files deletes files older than 24h,
    keeps recent files, and preserves SQLite database files.
    """
    now = time.time()
    cutoff_25h_ago = now - (25 * 3600)
    recent_1h_ago = now - (1 * 3600)

    # 1. Expired file (> 24h old)
    old_file = tmp_path / "Books_Indent_old.pdf"
    old_file.write_text("dummy old content")
    os.utime(str(old_file), (cutoff_25h_ago, cutoff_25h_ago))

    # 2. Fresh file (< 24h old)
    fresh_file = tmp_path / "Books_Indent_fresh.pdf"
    fresh_file.write_text("dummy fresh content")
    os.utime(str(fresh_file), (recent_1h_ago, recent_1h_ago))

    # 3. Protected DB file (must never be deleted even if old)
    db_file = tmp_path / "librereq.db"
    db_file.write_text("sqlite dummy")
    os.utime(str(db_file), (cutoff_25h_ago, cutoff_25h_ago))

    deleted = cleanup_old_files(storage_dir=tmp_path, max_age_seconds=24 * 3600)
    assert deleted == 1
    assert not old_file.exists(), "Old file should have been deleted"
    assert fresh_file.exists(), "Fresh file must be preserved"
    assert db_file.exists(), "Database file must be protected from deletion"


def test_conversion_timeout_falling_back_to_reportlab(tmp_path):
    """
    Simulates a LibreOffice conversion timeout (or failure) and verifies that
    generate_pdf falls back to ReportLab and returns a valid PDF with pdf_method='reportlab'.
    """
    with open(SAMPLE_JSON_TEMPLATE, "r", encoding="utf-8") as f:
        template_dict = json.load(f)
    template = IndentTemplate(template_dict)
    dummy_rows = [
        {
            "sl_no": 1,
            "title": "Software Engineering",
            "authors": "Ian Sommerville",
            "publisher_edition_year": "Pearson, 2011",
            "type": "Text book",
            "sem_strength": "V Sem (180)",
            "copies_requested": None,
            "copies_available": None,
            "copies_recommended": None
        },
        {
            "sl_no": 2,
            "title": "Clean Code",
            "authors": "Robert C. Martin",
            "publisher_edition_year": "Prentice Hall, 2008",
            "type": "Text book",
            "sem_strength": "V Sem (180)",
            "copies_requested": None,
            "copies_available": None,
            "copies_recommended": None
        }
    ]

    out_pdf = tmp_path / "timeout_fallback_test.pdf"

    # Patch convert_xlsx_with_libreoffice to simulate timeout / failure
    with patch("app.services.pdf_generator.convert_xlsx_with_libreoffice", return_value=False):
        pdf_path, pdf_method = generate_pdf(SAMPLE_XLSX_PATH, template, dummy_rows, out_pdf)

    assert pdf_method == "reportlab"
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 0

    doc = fitz.open(str(pdf_path))
    assert len(doc) >= 1
    text = doc[0].get_text()
    assert "Software Engineering" in text
    assert "Clean Code" in text
    doc.close()


def test_env_var_settings_contract():
    """Verifies that configurable settings have valid default types."""
    assert isinstance(CLASS_STRENGTH, int)
    assert CLASS_STRENGTH > 0
    assert isinstance(MAX_UPLOAD_MB, int)
    assert MAX_UPLOAD_MB > 0
    assert isinstance(WATERMARK_TEXT, str)
    assert len(WATERMARK_TEXT) > 0
    assert isinstance(WATERMARK_ENABLED_DEFAULT, bool)


def test_static_file_serving_spa():
    """
    Verifies single-service routing:
    - Root "/" serves index HTML.
    - Fallback client route serves index HTML.
    - /docs serves API documentation.
    - Non-existent API route returns structured JSON error contract.
    """
    resp_root = client.get("/")
    assert resp_root.status_code == 200
    assert "text/html" in resp_root.headers.get("content-type", "")

    resp_client_route = client.get("/result")
    assert resp_client_route.status_code == 200
    assert "text/html" in resp_client_route.headers.get("content-type", "")

    resp_docs = client.get("/docs")
    assert resp_docs.status_code == 200

    resp_bad_api = client.get("/api/nonexistent_endpoint")
    assert resp_bad_api.status_code == 404
    assert resp_bad_api.headers.get("content-type") == "application/json"
    data = resp_bad_api.json()
    assert "error_code" in data
    assert "message" in data
