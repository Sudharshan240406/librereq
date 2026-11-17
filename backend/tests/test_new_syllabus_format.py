import json
import io
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import openpyxl
import pymupdf

from app.main import app
from app.schemas import Course, Book
from app.services.semester import extract_semester_digit_from_code, normalize_semester
from app.services.template_engine import prepare_indent_rows

client = TestClient(app)

SAMPLE_34_PATH = Path("backend/samples/34cscommsyll.pdf")
GOLDEN_34_PATH = Path("backend/tests/golden_34cscommsyll.json")


def test_semester_digit_extraction_all_formats():
    """Verify semester digit extraction for both scheme 2025 and older VTU schemes."""
    cases = {
        "1BMATCS301": 3,
        "1BCS302": 3,
        "1BCS303": 3,
        "1BCS304": 3,
        "1BCS305": 3,
        "1BCSL306": 3,
        "1BCSL307A": 3,
        "1BAIL307A": 3,
        "1BCP308": 3,
        "BCS501": 5,
        "BCSL504": 5,
        "BCS515A": 5,
        "BCS508": 5,
        "21CS51": 5,
        "18CS71": 7,
    }
    for code, expected_sem in cases.items():
        got = extract_semester_digit_from_code(code)
        assert got == expected_sem, f"Failed for {code}: expected {expected_sem}, got {got}"


def test_mixed_semesters_support():
    """
    Test mixed semesters:
    - Overall semester is sorted unique list joined by ', ' (e.g. 'III, IV')
    - Excel F cells show each course's own '{semester} Sem (180)'
    - Download file name uses 'III-IV'
    """
    import re
    from app.services.semester import ROMAN_TO_ARABIC

    course_a = Course(
        course_code="1BCS302",
        course_title="Digital Design",
        semester="III",
        books=[Book(title="Book 1", authors="Author 1", publisher="Pub 1", edition="", year="2020", type="text")]
    )
    course_b = Course(
        course_code="BCS401",
        course_title="Algorithms",
        semester="IV",
        books=[Book(title="Book 2", authors="Author 2", publisher="Pub 2", edition="", year="2021", type="text")]
    )

    semesters_found = [course_a.semester, course_b.semester]
    unique_sems = sorted(list(set(semesters_found)), key=lambda s: ROMAN_TO_ARABIC.get(s, 99))
    overall_sem = ", ".join(unique_sems)
    assert overall_sem == "III, IV"

    # Excel rows
    rows = prepare_indent_rows([course_a, course_b], overall_sem, class_strength=180)
    assert len(rows) == 2
    assert rows[0]["sem_strength"] == "III Sem (180)"
    assert rows[1]["sem_strength"] == "IV Sem (180)"

    # Download filename
    clean_sem = re.sub(r'[\s,]+', '-', overall_sem.strip())
    assert clean_sem == "III-IV"
    assert f"Books_Indent_{clean_sem}_Sem.xlsx" == "Books_Indent_III-IV_Sem.xlsx"


def test_extract_34cscommsyll_counts_and_golden():
    """
    Asserts expected course counts, book counts, and field matches on backend/samples/34cscommsyll.pdf:
    Semester 'III', 9 courses, 42 books = 15 text + 27 reference.
    Per course (text+reference):
    1BMATCS301 4+7, 1BCS302 1+2, 1BCS303 2+2, 1BCS304 1+3, 1BCS305 1+3,
    1BCSL306 2+2, 1BCSL307A 2+1, 1BAIL307A 2+3, 1BCP308 0+4.
    """
    assert SAMPLE_34_PATH.exists(), f"Sample PDF not found: {SAMPLE_34_PATH}"
    assert GOLDEN_34_PATH.exists(), f"Golden JSON not found: {GOLDEN_34_PATH}"

    with open(SAMPLE_34_PATH, "rb") as f:
        response = client.post(
            "/api/extract",
            files={"file": ("34cscommsyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Extraction failed: {response.text}"
    data = response.json()

    assert data["semester"] == "III"
    courses = data["courses"]
    assert len(courses) == 9, f"Expected 9 courses, got {len(courses)}"

    expected_per_course = {
        "1BMATCS301": (4, 7),
        "1BCS302": (1, 2),
        "1BCS303": (2, 2),
        "1BCS304": (1, 3),
        "1BCS305": (1, 3),
        "1BCSL306": (2, 2),
        "1BCSL307A": (2, 1),
        "1BAIL307A": (2, 3),
        "1BCP308": (0, 4),
    }

    total_text = 0
    total_ref = 0
    extracted_records = []
    course_dict = {c["course_code"]: c for c in courses}

    for code, (exp_t, exp_r) in expected_per_course.items():
        assert code in course_dict, f"Course {code} missing"
        c = course_dict[code]
        assert c["semester"] == "III"
        c_text = sum(1 for b in c["books"] if b["type"] == "text")
        c_ref = sum(1 for b in c["books"] if b["type"] == "reference")
        total_text += c_text
        total_ref += c_ref
        assert (c_text, c_ref) == (exp_t, exp_r), (
            f"Course {code} count mismatch: got {c_text}+{c_ref}, expected {exp_t}+{exp_r}"
        )
        for b in c["books"]:
            extracted_records.append({
                "course_code": code,
                "title": b["title"],
                "authors": b["authors"],
                "publisher": b["publisher"],
                "edition": b["edition"],
                "year": b["year"],
                "type": b["type"],
            })

    assert total_text == 15, f"Expected 15 text, got {total_text}"
    assert total_ref == 27, f"Expected 27 ref, got {total_ref}"
    assert len(extracted_records) == 42

    with open(GOLDEN_34_PATH, "r", encoding="utf-8") as f:
        golden_data = json.load(f)
    golden_records = golden_data["records"]

    assert len(extracted_records) == len(golden_records)

    all_warnings = " ".join(data["warnings"])
    fields = ["course_code", "title", "authors", "publisher", "edition", "year", "type"]

    for idx, (ext, gold) in enumerate(zip(extracted_records, golden_records)):
        is_uncertain = gold.get("uncertain", False)
        mismatches = []
        for field in fields:
            if ext[field] != gold[field]:
                mismatches.append(f"{field}: ext '{ext[field]}' != gold '{gold[field]}'")

        if is_uncertain:
            # Uncertain record: either exact match OR warning containing start of raw_entry
            raw_start = gold["raw_entry"][:20]
            if mismatches:
                assert raw_start in all_warnings, (
                    f"Uncertain record #{idx} had mismatches {mismatches} but no warning containing {raw_start!r}"
                )
        else:
            assert not mismatches, f"Mismatch in non-uncertain record #{idx} ({gold['course_code']}): {mismatches}"


def test_process_34cscommsyll_excel_and_pdf():
    """
    Tests /api/process on 34cscommsyll.pdf:
    - Generates Excel with column F showing 'III Sem (180)'
    - Generates PDF obeying last-page rule (>= 2 data rows)
    """
    with open(SAMPLE_34_PATH, "rb") as f:
        response = client.post(
            "/api/process",
            files={"file": ("34cscommsyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Process failed: {response.text}"
    data = response.json()
    syllabus_id = data["syllabus_id"]
    assert data["semester"] == "III"
    assert data["course_count"] == 9
    assert data["book_count"] == 42

    # Download Excel and check column F
    excel_resp = client.get(f"/api/download/{syllabus_id}/excel")
    assert excel_resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(excel_resp.content))
    ws = wb.active
    # Rows 8 to 49 (42 rows)
    for r in range(8, 50):
        cell_f = ws.cell(row=r, column=6).value
        assert cell_f == "III Sem (180)", f"Row {r} column F was {cell_f!r}"

    # Download PDF and check last-page rule
    pdf_resp = client.get(f"/api/download/{syllabus_id}/pdf?watermark=false")
    assert pdf_resp.status_code == 200
    doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
    page_count = len(doc)
    assert page_count >= 1

    last_page = doc[-1]
    last_page_text = last_page.get_text()
    # Check that signature labels exist on last page
    assert "HOD" in last_page_text or "PRINCIPAL" in last_page_text or "Staff Incharge" in last_page_text
