import pytest
from app.services.semester import (
    normalize_semester,
    extract_semester_digit_from_code,
    cross_check_semester,
)
from app.services.book_parser import parse_book_fields


def test_semester_normalization():
    assert normalize_semester("5") == "V"
    assert normalize_semester("V") == "V"
    assert normalize_semester("Semester 5") == "V"
    assert normalize_semester("Semester V") == "V"
    assert normalize_semester("3") == "III"
    assert normalize_semester("VII") == "VII"
    assert normalize_semester("invalid") == ""


def test_extract_semester_digit():
    assert extract_semester_digit_from_code("BCS501") == 5
    assert extract_semester_digit_from_code("BCSL504") == 5
    assert extract_semester_digit_from_code("BCS515A") == 5
    assert extract_semester_digit_from_code("BAI515A") == 5
    assert extract_semester_digit_from_code("21CS51") == 5
    assert extract_semester_digit_from_code("BCS301") == 3


def test_cross_check_semester():
    # Matching
    assert cross_check_semester("V", "BCS501") is None
    assert cross_check_semester("5", "BCS502") is None
    # Mismatch
    mismatch_warn = cross_check_semester("V", "BCS301")
    assert mismatch_warn is not None
    assert "mismatch" in mismatch_warn.lower()


def test_parse_book_fields_formats():
    # 1. Colon format
    b1, _ = parse_book_fields("Roger S. Pressman: Software Engineering-A Practitioners approach, 7th Edition, Tata McGraw Hill.", "text")
    assert b1.authors == "Roger S. Pressman"
    assert b1.title == "Software Engineering-A Practitioners approach"
    assert b1.edition == "7th Edition"
    assert b1.publisher == "Tata McGraw Hill"
    assert b1.year == ""
    assert b1.type == "text"

    # 2. Quotes with title first
    b2, _ = parse_book_fields('“Software Engineering: Principles and Practice", Hans van Vliet, Wiley India, 3rd Edition, 2010.', "reference")
    assert b2.authors == "Hans van Vliet"
    assert b2.title == "Software Engineering: Principles and Practice"
    assert b2.edition == "3rd Edition"
    assert b2.publisher == "Wiley India"
    assert b2.year == "2010"
    assert b2.type == "reference"

    # 3. Dash format
    b3, _ = parse_book_fields("Unix System Programming Using C++ - Terrence Chan, PHI, 1999.", "reference")
    assert b3.authors == "Terrence Chan"
    assert b3.title == "Unix System Programming Using C++"
    assert b3.publisher == "PHI"
    assert b3.year == "1999"

    # 4. Comma-separated with unnumbered entry
    b4, _ = parse_book_fields("Stuart J. Russell and Peter Norvig, Artificial Intelligence, 3rd Edition, Pearson, 2015", "text")
    assert b4.authors == "Stuart J. Russell and Peter Norvig"
    assert b4.title == "Artificial Intelligence"
    assert b4.edition == "3rd Edition"
    assert b4.publisher == "Pearson"
    assert b4.year == "2015"
