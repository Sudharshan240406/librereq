from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.course_splitter import CourseRawData, PageData
from app.services.semester import resolve_course_semester

client = TestClient(app)


def test_resolve_course_semester_prefers_code_over_mismatching_header():
    sem, warn = resolve_course_semester("III", "1BCS401")
    assert sem == "IV"
    assert warn is not None
    assert "mismatch" in warn.lower()
    assert "IV" in warn


def test_resolve_course_semester_silent_when_header_missing():
    sem, warn = resolve_course_semester("", "BCS501")
    assert sem == "V"
    assert warn is None

    sem2, warn2 = resolve_course_semester(None, "1BMATCS301")
    assert sem2 == "III"
    assert warn2 is None


def test_resolve_course_semester_falls_back_to_header_when_code_has_no_digit():
    sem, warn = resolve_course_semester("IV", "CSLAB")
    assert sem == "IV"
    assert warn is None


def test_resolve_course_semester_empty_when_neither_valid():
    sem, warn = resolve_course_semester("", "CSLAB")
    assert sem == ""
    assert warn is None


def test_extract_endpoint_uses_course_code_semester_and_handles_missing_header():
    course_text_1 = (
        "Suggested Learning Resources:\n"
        "Textbooks:\n"
        "1. Thomas H. Cormen, Introduction to Algorithms, 3rd Edition, PHI, 2009.\n"
    )
    course_text_2 = (
        "Suggested Learning Resources:\n"
        "Textbooks:\n"
        "1. Abraham Silberschatz, Operating System Concepts, 9th Edition, Wiley, 2013.\n"
    )
    fake_courses = [
        CourseRawData(
            course_code="1BCS401",
            course_title="Analysis & Design of Algorithms",
            semester="III",  # wrong header semester
            start_page=1,
            end_page=1,
            pages=[PageData(page_number=1, text=course_text_1)],
            warnings=[],
        ),
        CourseRawData(
            course_code="1BCS403",
            course_title="Operating Systems",
            semester="",  # missing header semester
            start_page=2,
            end_page=2,
            pages=[PageData(page_number=2, text=course_text_2)],
            warnings=[],
        ),
    ]

    with patch("app.routers.extract.read_pdf", return_value=[PageData(page_number=1, text="dummy")]), \
         patch("app.routers.extract.split_courses", return_value=fake_courses):
        res = client.post(
            "/api/extract",
            files={"file": ("test.pdf", b"%PDF-1.4 dummy", "application/pdf")},
        )

    assert res.status_code == 200
    data = res.json()
    assert data["semester"] == "IV"
    assert [c["semester"] for c in data["courses"]] == ["IV", "IV"]
    assert len(data["warnings"]) == 1
    assert "mismatch" in data["warnings"][0].lower()
    assert "1BCS401" in data["warnings"][0]
    assert not any("could not be found in course header" in w.lower() for w in data["warnings"])


def test_extract_endpoint_returns_422_when_neither_code_nor_header_has_semester():
    course_text = (
        "Suggested Learning Resources:\n"
        "Textbooks:\n"
        "1. Thomas H. Cormen, Introduction to Algorithms, 3rd Edition, PHI, 2009.\n"
    )
    fake_courses = [
        CourseRawData(
            course_code="CSLAB",
            course_title="General Lab",
            semester="",
            start_page=1,
            end_page=1,
            pages=[PageData(page_number=1, text=course_text)],
            warnings=[],
        )
    ]

    with patch("app.routers.extract.read_pdf", return_value=[PageData(page_number=1, text="dummy")]), \
         patch("app.routers.extract.split_courses", return_value=fake_courses):
        res = client.post(
            "/api/extract",
            files={"file": ("test.pdf", b"%PDF-1.4 dummy", "application/pdf")},
        )

    assert res.status_code == 422
    assert res.json()["error_code"] == "NO_SEMESTER_FOUND"
