import io
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import openpyxl
import pymupdf

from app.main import app
from app.services.template_engine import format_pub_ed_year, IndentTemplate
from app.db.session import SessionLocal, init_db
from app.db.models import SyllabusModel, CourseModel, BookModel, ExportModel

client = TestClient(app)


def get_sample_pdf_path() -> Path:
    candidates = [
        Path("backend/samples/3csesyll.pdf"),
        Path("samples/3csesyll.pdf"),
        Path(__file__).parent.parent / "samples" / "3csesyll.pdf",
    ]
    for p in candidates:
        if p.exists():
            return p.resolve()
    raise FileNotFoundError("Could not find samples/3csesyll.pdf")


def test_process_end_to_end_3csesyll():
    """
    End-to-end test of POST /api/process on samples/3csesyll.pdf.
    Asserts:
    - 200 OK with correct response contract
    - 9 courses, 39 books, semester V
    - Exactly 1 warning (BAI515A normalization)
    - Valid download URLs
    - Database records created
    """
    init_db()
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/process",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Processing failed: {response.text}"
    data = response.json()

    assert "syllabus_id" in data and len(data["syllabus_id"]) > 0
    s_id = data["syllabus_id"]
    assert data["semester"] == "V"
    assert data["course_count"] == 9
    assert data["book_count"] == 39
    assert len(data["warnings"]) == 1
    assert "BAI515A" in data["warnings"][0] and "BCS515A" in data["warnings"][0]
    assert data["pdf_method"] in ["libreoffice", "reportlab"]
    assert data["downloads"]["xlsx"] == f"/api/download/{s_id}/xlsx"
    assert data["downloads"]["pdf"] == f"/api/download/{s_id}/pdf"

    # Verify Database records
    db = SessionLocal()
    try:
        s_record = db.query(SyllabusModel).filter(SyllabusModel.id == s_id).first()
        assert s_record is not None
        assert s_record.semester == "V"
        assert s_record.status == "completed"

        courses_db = db.query(CourseModel).filter(CourseModel.syllabus_id == s_id).all()
        assert len(courses_db) == 9

        books_db = db.query(BookModel).filter(BookModel.syllabus_id == s_id).all()
        assert len(books_db) == 39

        exports_db = db.query(ExportModel).filter(ExportModel.syllabus_id == s_id).all()
        assert len(exports_db) == 2
        formats = {e.format for e in exports_db}
        assert formats == {"xlsx", "pdf"}
    finally:
        db.close()


def test_process_excel_structure_and_golden_data():
    """
    Downloads and inspects the generated Books Indent Excel spreadsheet:
    - 39 data rows (rows 8 to 46)
    - Continuous Sl No 1..39 in Column A
    - Title/Author/Publisher-Edition-Year/Type match golden_3csesyll.json row by row
    - F cells read 'V Sem (180)'
    - G cells empty
    - Library columns (H, I, J, K) empty
    - Merged ranges match template form
    - Column widths match template
    - Text books before references within each course
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        res_proc = client.post("/api/process", files={"file": ("3csesyll.pdf", f, "application/pdf")})
    assert res_proc.status_code == 200
    s_id = res_proc.json()["syllabus_id"]

    res_dl = client.get(f"/api/download/{s_id}/xlsx")
    assert res_dl.status_code == 200
    assert res_dl.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert 'filename="Books_Indent_V_Sem.xlsx"' in res_dl.headers["content-disposition"]

    # Open workbook with openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(res_dl.content))
    ws = wb.worksheets[0]

    # Check Page Setup
    assert ws.page_setup.orientation == "landscape"
    assert ws.print_title_rows in ["6:7", "$6:$7"]

    # Check Merged Ranges
    merged_ranges = {str(r) for r in ws.merged_cells.ranges}
    expected_header_merges = [
        "A1:K1", "A2:K2", "A3:K3", "A4:E4", "A5:G5", "H5:K5",
        "A6:A7", "B6:B7", "C6:C7", "D6:D7", "E6:E7", "F6:F7", "G6:G7", "H6:I7", "J6:K6"
    ]
    for em in expected_header_merges:
        assert em in merged_ranges, f"Expected merged range {em} not found in sheet"

    # Signature merges (row 47 for 39 rows: 8..46 data, 47 sig)
    assert "A47:B47" in merged_ranges
    assert "C47:E47" in merged_ranges
    assert "G47:K47" in merged_ranges
    assert ws["A47"].value.strip() == "HOD"
    assert ws["C47"].value.strip() == "Chief Librarian"
    assert ws["G47"].value.strip() == "Principal"

    # Check Header Texts
    assert "K.S INSTITUTE OF TECHNOLOGY" in ws["A1"].value
    assert "LIBRARY AND INFORMATION CENTRE" in ws["A2"].value
    assert "BOOKS INDENT" in ws["A3"].value
    assert "Department :" in ws["A4"].value
    assert ws["A5"].value == "To be filled by the Department"
    assert ws["H5"].value == "To be filled by the Library"
    assert ws["A6"].value in ["Sl. No.", "Sl No."]
    assert ws["B6"].value == "Title/s"
    assert ws["C6"].value == "Author/s"
    assert "Publisher/" in ws["D6"].value and "Edition/ Year" in ws["D6"].value
    assert ws["E6"].value == "Text book/ Reference"
    assert ws["F6"].value == "Sem and Class Strength"
    assert ws["G6"].value == "No. of Copies Requested"
    assert "No. of Copies Available" in ws["H6"].value
    assert ws["J6"].value == "No. of Copies Recommended"
    assert ws["J7"].value == "Chief Librarian"
    assert ws["K7"].value == "Principal"

    # Check Column Widths
    template = IndentTemplate.load("ksit_books_indent")
    for col_info in template.columns:
        col_letter = col_info["col"]
        expected_w = float(col_info["width"])
        actual_w = ws.column_dimensions[col_letter].width
        assert actual_w == expected_w, f"Column {col_letter} width mismatch: {actual_w} vs {expected_w}"

    # Load Golden Records for row-by-row comparison
    golden_path = Path(__file__).parent / "golden_3csesyll.json"
    with open(golden_path, "r", encoding="utf-8") as gf:
        golden_records = json.load(gf)

    assert len(golden_records) == 39

    # Check Data Rows: 8 to 46 (39 data rows)
    data_rows = list(range(8, 47))
    assert len(data_rows) == 39

    for idx, row_num in enumerate(data_rows):
        gold = golden_records[idx]
        sl = ws[f"A{row_num}"].value
        title = ws[f"B{row_num}"].value
        authors = ws[f"C{row_num}"].value
        pub_ed_yr = ws[f"D{row_num}"].value
        b_type = ws[f"E{row_num}"].value
        sem_str = ws[f"F{row_num}"].value
        copies_req = ws[f"G{row_num}"].value
        h_val = ws[f"H{row_num}"].value
        i_val = ws[f"I{row_num}"].value
        j_val = ws[f"J{row_num}"].value
        k_val = ws[f"K{row_num}"].value

        # A: Sl No 1..39
        assert sl == idx + 1, f"Row {row_num}: Expected Sl No {idx + 1}, got {sl}"

        # B: Title
        assert title == gold["title"], f"Row {row_num} title mismatch:\n  Got: {title!r}\n  Expected: {gold['title']!r}"

        # C: Author/s
        assert authors == gold["authors"], f"Row {row_num} author mismatch:\n  Got: {authors!r}\n  Expected: {gold['authors']!r}"

        # D: Publisher/ Edition/ Year
        exp_pub_ed_yr = format_pub_ed_year(
            type("DummyBook", (), {"publisher": gold["publisher"], "edition": gold["edition"], "year": gold["year"]})()
        )
        assert (pub_ed_yr or "") == exp_pub_ed_yr, f"Row {row_num} pub_ed_yr mismatch: {pub_ed_yr!r} vs {exp_pub_ed_yr!r}"

        # E: Text book / Reference
        exp_type = "Text book" if gold["type"] == "text" else "Reference"
        assert b_type == exp_type, f"Row {row_num} type mismatch: {b_type!r} vs {exp_type!r}"

        # F: Sem and Class Strength
        assert sem_str == "V Sem (180)", f"Row {row_num} sem_strength mismatch: {sem_str}"

        # G: Copies requested empty by default
        assert copies_req is None or copies_req == "", f"Row {row_num} G should be empty, got {copies_req}"

        # H..K: Library cells empty
        for col_name, cell_val in [("H", h_val), ("I", i_val), ("J", j_val), ("K", k_val)]:
            assert cell_val is None or cell_val == "", f"Row {row_num} column {col_name} should be empty, got {cell_val}"


def test_process_pdf_generation_and_content():
    """
    Downloads and inspects the generated Books Indent PDF:
    - Starts with %PDF
    - Has at least 1 page
    - Contains text 'Books Indent'
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        res_proc = client.post("/api/process", files={"file": ("3csesyll.pdf", f, "application/pdf")})
    assert res_proc.status_code == 200
    s_id = res_proc.json()["syllabus_id"]

    res_dl = client.get(f"/api/download/{s_id}/pdf")
    assert res_dl.status_code == 200
    assert res_dl.headers["content-type"] == "application/pdf"
    assert 'filename="Books_Indent_V_Sem.pdf"' in res_dl.headers["content-disposition"]

    pdf_bytes = res_dl.content
    assert pdf_bytes.startswith(b"%PDF"), "PDF does not start with %PDF magic bytes"

    # Inspect PDF with PyMuPDF
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    assert len(doc) >= 1, "PDF should have at least 1 page"

    all_text = ""
    for page in doc:
        all_text += page.get_text() + "\n"
    doc.close()

    assert "BOOKS INDENT" in all_text.upper(), "PDF text does not contain 'BOOKS INDENT'"


def test_last_pdf_page_has_at_least_two_books_and_signatures():
    """
    FIX 2 Test: Asserts that with the 39-book sample, the last PDF page contains
    at least 2 book rows (e.g. Sl 38 and 39) and the signature labels (HOD, Chief Librarian, Principal).
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        res_proc = client.post("/api/process", files={"file": ("3csesyll.pdf", f, "application/pdf")})
    assert res_proc.status_code == 200
    s_id = res_proc.json()["syllabus_id"]

    res_dl = client.get(f"/api/download/{s_id}/pdf")
    assert res_dl.status_code == 200
    pdf_bytes = res_dl.content

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    assert len(doc) >= 1
    last_page = doc[-1]
    last_text = last_page.get_text()
    doc.close()

    # Check for signature labels
    assert "HOD" in last_text, "Last page missing 'HOD'"
    assert "Chief Librarian" in last_text, "Last page missing 'Chief Librarian'"
    assert "Principal" in last_text, "Last page missing 'Principal'"

    # Check for at least 2 book data rows (e.g. Sl 38 and 39)
    has_book_38 = "38" in last_text and ("Text Book of Environmental" in last_text or "Pratiba Singh" in last_text)
    has_book_39 = "39" in last_text and ("Elements of Environmental" in last_text or "Meenakshi" in last_text)

    assert has_book_38, "Last page missing book row 38"
    assert has_book_39, "Last page missing book row 39"


def test_download_error_cases():
    """
    Asserts error responses for download endpoint:
    - 404 for unknown syllabus_id
    - 400 for unsupported format
    """
    # 404 unknown ID
    r_xlsx = client.get("/api/download/nonexistent_syllabus_id/xlsx")
    assert r_xlsx.status_code == 404
    assert r_xlsx.json()["error_code"] == "FILE_NOT_FOUND"

    r_pdf = client.get("/api/download/nonexistent_syllabus_id/pdf")
    assert r_pdf.status_code == 404
    assert r_pdf.json()["error_code"] == "FILE_NOT_FOUND"

    # 400 invalid format
    r_inv = client.get("/api/download/some_id/docx")
    assert r_inv.status_code == 400
    assert r_inv.json()["error_code"] == "INVALID_FORMAT"


def test_process_error_cases():
    """
    Asserts error responses for /api/process:
    - Not a PDF (400)
    - Empty file (400)
    - File too large (413)
    - Scanned PDF (422)
    - No courses found (422)
    """
    # 1. Not a PDF
    r1 = client.post("/api/process", files={"file": ("syllabus.txt", io.BytesIO(b"abc"), "text/plain")})
    assert r1.status_code == 400
    assert r1.json()["error_code"] == "INVALID_FILE_TYPE"

    # 2. Empty file
    r2 = client.post("/api/process", files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")})
    assert r2.status_code == 400
    assert r2.json()["error_code"] == "EMPTY_FILE"

    # 3. File too large
    large_bytes = b"%PDF-" + (b"0" * (21 * 1024 * 1024))
    r3 = client.post("/api/process", files={"file": ("large.pdf", io.BytesIO(large_bytes), "application/pdf")})
    assert r3.status_code == 413
    assert r3.json()["error_code"] == "FILE_TOO_LARGE"

    # 4. Scanned PDF (no text)
    doc = pymupdf.open()
    doc.new_page()
    b_scanned = doc.tobytes()
    doc.close()
    r4 = client.post("/api/process", files={"file": ("scanned.pdf", io.BytesIO(b_scanned), "application/pdf")})
    assert r4.status_code == 422
    assert r4.json()["error_code"] == "SCANNED_PDF_NOT_SUPPORTED"

    # 5. Valid PDF with no courses
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Cooking recipes and culinary tips without any syllabus.")
    b_nocourses = doc.tobytes()
    doc.close()
    r5 = client.post("/api/process", files={"file": ("recipes.pdf", io.BytesIO(b_nocourses), "application/pdf")})
    assert r5.status_code == 422
    assert r5.json()["error_code"] == "NO_COURSES_FOUND"
    assert "This PDF does not look like a VTU syllabus" in r5.json()["message"]


def test_process_zero_books_returns_422():
    """Asserts that a PDF with a valid course header but zero detected books returns 422 NO_BOOKS_FOUND."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (50, 50),
        "Applied Chemistry for CSE\nCourse Title: Applied Chemistry\nCourse Code: BCHES102/202\nSemester: I\nCIE Marks 50\n",
    )
    b_nobooks = doc.tobytes()
    doc.close()
    res = client.post("/api/process", files={"file": ("nobooks.pdf", io.BytesIO(b_nobooks), "application/pdf")})
    assert res.status_code == 422
    assert res.json()["error_code"] == "NO_BOOKS_FOUND"
    assert "No textbook or reference book entries" in res.json()["message"]


def _assert_docs_disabled(monkeypatch, var_name: str, var_value: str):
    import importlib
    import app.config as app_config
    import app.main as app_main

    try:
        with monkeypatch.context() as mp:
            mp.delenv("DISABLE_DOCS", raising=False)
            mp.delenv("ENV", raising=False)
            mp.setenv(var_name, var_value)
            importlib.reload(app_config)
            importlib.reload(app_main)
            docs_client = TestClient(app_main.app)
            for route in ("/docs", "/redoc", "/openapi.json"):
                assert docs_client.get(route).status_code == 404
            assert docs_client.get("/health").status_code == 200
    finally:
        importlib.reload(app_config)
        importlib.reload(app_main)


def test_disable_docs_flag_blocks_docs_routes(monkeypatch):
    """DISABLE_DOCS=true disables /docs, /redoc, and /openapi.json while keeping /health open."""
    _assert_docs_disabled(monkeypatch, "DISABLE_DOCS", "true")


def test_env_production_blocks_docs_routes(monkeypatch):
    """ENV=production disables /docs, /redoc, and /openapi.json while keeping /health open."""
    _assert_docs_disabled(monkeypatch, "ENV", "production")
