import io
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config import MAX_UPLOAD_MB

client = TestClient(app)


def get_sample_pdf_path() -> Path:
    candidates = [
        Path("backend/samples/3csesyll.pdf"),
        Path("samples/3csesyll.pdf"),
        Path(__file__).parent.parent / "samples" / "3csesyll.pdf",
        Path(__file__).parent.parent.parent / "samples" / "3csesyll.pdf",
    ]
    for p in candidates:
        if p.exists():
            return p.resolve()
    raise FileNotFoundError("Could not find samples/3csesyll.pdf")


def test_health_check():
    """GET /health should return 200 with status ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json().get("status") == "ok"


def test_extract_syllabus_counts_and_structure():
    """
    Asserts expected course counts and book counts on samples/3csesyll.pdf:
    9 courses, 39 books = 14 text + 25 reference.
    Per course (text+reference):
    BCS501 2+2, BCS502 1+3, BCS503 1+5, BCSL504 2+0, BCS515A 2+0,
    BCS515B 1+4, BCS515C 2+3, BCS515D 1+0, BCS508 2+8.
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/extract",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Extraction failed: {response.text}"
    data = response.json()

    # Verify overall metadata
    assert data["semester"] == "V"
    assert data["class_strength"] == 180

    courses = data["courses"]
    assert len(courses) == 9, f"Expected 9 courses, got {len(courses)}"

    expected_per_course = {
        "BCS501": (2, 2),
        "BCS502": (1, 3),
        "BCS503": (1, 5),
        "BCSL504": (2, 0),
        "BCS515A": (2, 0),
        "BCS515B": (1, 4),
        "BCS515C": (2, 3),
        "BCS515D": (1, 0),
        "BCS508": (2, 8),
    }

    total_text = 0
    total_ref = 0

    course_dict = {c["course_code"]: c for c in courses}
    for code, (exp_t, exp_r) in expected_per_course.items():
        assert code in course_dict, f"Course {code} missing from extracted courses"
        c = course_dict[code]
        assert c["semester"] == "V"
        c_text = sum(1 for b in c["books"] if b["type"] == "text")
        c_ref = sum(1 for b in c["books"] if b["type"] == "reference")
        total_text += c_text
        total_ref += c_ref
        assert (c_text, c_ref) == (exp_t, exp_r), (
            f"Course {code} books count mismatch: got {c_text}+{c_ref}, expected {exp_t}+{exp_r}"
        )

    assert total_text == 14, f"Expected 14 textbooks, got {total_text}"
    assert total_ref == 25, f"Expected 25 reference books, got {total_ref}"
    assert total_text + total_ref == 39, f"Expected 39 total books, got {total_text + total_ref}"


def test_extract_exact_book_records():
    """
    Asserts exact contents for at least 5 key book records:
    - Pressman (BCS501)
    - Jalote (BCS501)
    - Hopcroft (BCS503)
    - Forouzan (BCS502)
    - Hans van Vliet (BCS501)
    - Russell & Norvig (BCS515B)
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/extract",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200
    data = response.json()
    course_dict = {c["course_code"]: c for c in data["courses"]}

    # 1. Roger S. Pressman
    bcs501_books = course_dict["BCS501"]["books"]
    pressman = next((b for b in bcs501_books if "Pressman" in b["authors"]), None)
    assert pressman is not None, "Pressman entry not found in BCS501"
    assert pressman["authors"] == "Roger S. Pressman"
    assert pressman["title"] == "Software Engineering-A Practitioners approach"
    assert pressman["edition"] == "7th Edition"
    assert pressman["publisher"] == "Tata McGraw Hill"
    assert pressman["year"] == ""
    assert pressman["type"] == "text"

    # 2. Pankaj Jalote
    jalote = next((b for b in bcs501_books if "Jalote" in b["authors"]), None)
    assert jalote is not None, "Jalote entry not found in BCS501"
    assert jalote["authors"] == "Pankaj Jalote"
    assert jalote["title"] == "An Integrated Approach to Software Engineering"
    assert jalote["publisher"] == "Wiley India"
    assert jalote["edition"] == ""
    assert jalote["year"] == ""
    assert jalote["type"] == "reference"

    # 3. Hans van Vliet
    vliet = next((b for b in bcs501_books if "Vliet" in b["authors"] or "vliet" in b["authors"].lower()), None)
    assert vliet is not None, "Hans van Vliet entry not found in BCS501"
    assert vliet["authors"] == "Hans van Vliet"
    assert vliet["title"] == "Software Engineering: Principles and Practice"
    assert vliet["edition"] == "3rd Edition"
    assert vliet["publisher"] == "Wiley India"
    assert vliet["year"] == "2010"
    assert vliet["type"] == "reference"

    # 4. Hopcroft
    bcs503_books = course_dict["BCS503"]["books"]
    hopcroft = next((b for b in bcs503_books if "Hopcroft" in b["authors"]), None)
    assert hopcroft is not None, "Hopcroft entry not found in BCS503"
    assert "John E Hopcroft" in hopcroft["authors"]
    assert hopcroft["title"] == "Introduction to Automata Theory, Languages and Computation"
    assert hopcroft["edition"] == "Second Edition"
    assert hopcroft["publisher"] == "Pearson"
    assert hopcroft["type"] == "text"

    # 5. Behrouz A. Forouzan
    bcs502_books = course_dict["BCS502"]["books"]
    forouzan = next((b for b in bcs502_books if "Forouzan" in b["authors"]), None)
    assert forouzan is not None, "Forouzan entry not found in BCS502"
    assert forouzan["authors"] == "Behrouz A. Forouzan"
    assert forouzan["title"] == "Data Communications and Networking"
    assert forouzan["edition"] == "5th Edition"
    assert forouzan["publisher"] == "Tata McGraw-Hill"
    assert forouzan["year"] == "2013"
    assert forouzan["type"] == "text"

    # 6. Stuart J. Russell & Peter Norvig (BCS515B, unnumbered textbook)
    bcs515b_books = course_dict["BCS515B"]["books"]
    russell = next((b for b in bcs515b_books if "Russell" in b["authors"]), None)
    assert russell is not None, "Russell & Norvig entry not found in BCS515B"
    assert russell["authors"] == "Stuart J. Russell and Peter Norvig"
    assert russell["title"] == "Artificial Intelligence"
    assert russell["edition"] == "3rd Edition"
    assert russell["publisher"] == "Pearson"
    assert russell["year"] == "2015"
    assert russell["type"] == "text"


def test_error_not_a_pdf():
    """Assert error contract for non-PDF file."""
    fake_txt = io.BytesIO(b"Hello world, this is a text file.")
    response = client.post(
        "/api/extract",
        files={"file": ("syllabus.txt", fake_txt, "text/plain")}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error_code"] == "INVALID_FILE_TYPE"
    assert "not a PDF" in data["message"]


def test_error_renamed_txt_to_pdf():
    """Assert error contract when a text file is renamed to .pdf."""
    fake_pdf = io.BytesIO(b"This is just plain text disguised as pdf.")
    response = client.post(
        "/api/extract",
        files={"file": ("fake.pdf", fake_pdf, "application/pdf")}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error_code"] == "INVALID_FILE_TYPE"
    assert "not a valid PDF" in data["message"]


def test_error_empty_file():
    """Assert error contract for empty (0 bytes) file."""
    empty_file = io.BytesIO(b"")
    response = client.post(
        "/api/extract",
        files={"file": ("empty.pdf", empty_file, "application/pdf")}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error_code"] == "EMPTY_FILE"
    assert "empty" in data["message"].lower()


def test_error_file_too_large(monkeypatch):
    """Assert error contract for file exceeding MAX_UPLOAD_MB."""
    # Create an oversized payload > 20 MB (21 MB)
    large_size = 21 * 1024 * 1024
    large_bytes = b"%PDF-" + (b"0" * (large_size - 5))
    large_file = io.BytesIO(large_bytes)
    response = client.post(
        "/api/extract",
        files={"file": ("oversized.pdf", large_file, "application/pdf")}
    )
    assert response.status_code == 413
    data = response.json()
    assert data["error_code"] == "FILE_TOO_LARGE"
    assert "exceeds" in data["message"].lower()


def test_error_no_courses_found():
    """Assert error contract for a valid PDF that contains no courses."""
    import pymupdf
    # Create a minimal valid PDF with random non-syllabus text
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "This is a random document about cooking recipes without any syllabus.")
    pdf_bytes = doc.tobytes()
    doc.close()

    response = client.post(
        "/api/extract",
        files={"file": ("recipes.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    )
    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "NO_COURSES_FOUND"
    assert data["message"] == "This PDF does not look like a VTU syllabus. No course header (title, semester, course code) was found. Please upload the official VTU syllabus PDF."


def test_error_scanned_pdf_not_supported():
    """Assert error contract for a scanned or image-only PDF with no extractable text."""
    import pymupdf
    # Create a valid PDF with an empty page (0 text)
    doc = pymupdf.open()
    doc.new_page()  # blank page
    pdf_bytes = doc.tobytes()
    doc.close()

    response = client.post(
        "/api/extract",
        files={"file": ("scanned.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    )
    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "SCANNED_PDF_NOT_SUPPORTED"
    assert "no extractable text" in data["message"].lower()


def test_extract_against_golden_json():
    """
    Compares the API extraction output against golden_3csesyll.json field by field
    for all 39 book records.
    """
    import json
    golden_path = Path(__file__).parent / "golden_3csesyll.json"
    if not golden_path.exists():
        golden_path = Path("tests/golden_3csesyll.json")
    with open(golden_path, "r", encoding="utf-8") as f:
        golden_records = json.load(f)

    assert len(golden_records) == 39, f"Expected 39 golden records, got {len(golden_records)}"

    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/extract",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Extraction failed: {response.text}"
    data = response.json()

    extracted_records = []
    for course in data["courses"]:
        for book in course["books"]:
            extracted_records.append({
                "course_code": course["course_code"],
                "title": book["title"],
                "authors": book["authors"],
                "publisher": book["publisher"],
                "edition": book["edition"],
                "year": book["year"],
                "type": book["type"],
            })

    assert len(extracted_records) == len(golden_records), (
        f"Record count mismatch: got {len(extracted_records)}, expected {len(golden_records)}"
    )

    fields = ["course_code", "title", "authors", "publisher", "edition", "year", "type"]
    for i, (ext, gold) in enumerate(zip(extracted_records, golden_records)):
        for field in fields:
            assert ext[field] == gold[field], (
                f"Mismatch in book #{i+1} ({gold['course_code']} - {gold['title']}) for field '{field}':\n"
                f"  Extracted: {ext[field]!r}\n"
                f"  Golden:    {gold[field]!r}"
            )


def test_extract_warnings_empty_for_sample_pdf():
    """
    Asserts that warnings for samples/3csesyll.pdf contains exactly the one
    course code normalization warning (BAI515A -> BCS515A) and nothing else.
    """
    pdf_path = get_sample_pdf_path()
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/extract",
            files={"file": ("3csesyll.pdf", f, "application/pdf")}
        )

    assert response.status_code == 200, f"Extraction failed: {response.text}"
    data = response.json()
    assert len(data["warnings"]) == 1, f"Expected exactly 1 warning, got {len(data['warnings'])}: {data['warnings']}"
    assert "BAI515A" in data["warnings"][0] and "BCS515A" in data["warnings"][0]


def test_safety_checks_warnings():
    """
    Validates safety checks via internal reason codes and plain-wording output:
    - Title or author empty => EMPTY_TITLE_OR_AUTHORS
    - Publisher only a year => PUBLISHER_IS_YEAR
    - Year not 4 digits => INVALID_YEAR
    - Word boundary violation => WORD_BOUNDARY
    - Authors may be inside the title => AUTHORS_IN_TITLE
    - Plain-wording warnings never contain 'mis-parsed' or 'boundary'.
    """
    from app.schemas import Book
    from app.services.book_parser import validate_book_reasons, validate_book_safety

    b1 = Book(title="", authors="Some Author", publisher="Some Pub", edition="", year="2020", type="text")
    r1 = validate_book_reasons(b1, "1. Some Author, , Some Pub, 2020")
    assert any(code == "EMPTY_TITLE_OR_AUTHORS" for code, _ in r1)

    b2 = Book(title="Sample Title", authors="Sample Author", publisher="2020", edition="", year="2020", type="text")
    r2 = validate_book_reasons(b2, "1. Sample Author, Sample Title, 2020, 2020")
    assert any(code == "PUBLISHER_IS_YEAR" for code, _ in r2)

    b3 = Book(title="Sample Title", authors="Sample Author", publisher="Sample Pub", edition="", year="20", type="text")
    r3 = validate_book_reasons(b3, "1. Sample Author, Sample Title, Sample Pub, 20")
    assert any(code == "INVALID_YEAR" for code, _ in r3)

    b4 = Book(title="vironmental Science", authors="Sample Author", publisher="Sample Pub", edition="", year="2020", type="text")
    r4 = validate_book_reasons(b4, "1. Sample Author, Environmental Science, Sample Pub, 2020")
    assert any(code == "WORD_BOUNDARY" for code, _ in r4)

    b5 = Book(title="Rajib Mall: Software Project Management", authors="Bob Hughes", publisher="McGraw", edition="", year="2018", type="text")
    r5 = validate_book_reasons(b5, "1. Bob Hughes, Rajib Mall: Software Project Management, McGraw, 2018")
    assert any(code == "AUTHORS_IN_TITLE" for code, _ in r5)

    b6 = Book(title="Computer Networks: Principles", authors="", publisher="Pearson", edition="", year="2019", type="text")
    r6 = validate_book_reasons(b6, "1. Computer Networks: Principles, Pearson, 2019")
    assert any(code == "AUTHORS_IN_TITLE" for code, _ in r6)

    for b, raw in [
        (b1, "1. Some Author, , Some Pub, 2020"),
        (b2, "1. Sample Author, Sample Title, 2020, 2020"),
        (b3, "1. Sample Author, Sample Title, Sample Pub, 20"),
        (b4, "1. Sample Author, Environmental Science, Sample Pub, 2020"),
        (b5, "1. Bob Hughes, Rajib Mall: Software Project Management, McGraw, 2018"),
        (b6, "1. Computer Networks: Principles, Pearson, 2019"),
    ]:
        for w in validate_book_safety(b, raw):
            assert "mis-parsed" not in w.lower()
            assert "boundary" not in w.lower()

