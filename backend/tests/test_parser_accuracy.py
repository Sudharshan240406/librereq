from pathlib import Path

from app.services.book_parser import extract_books_for_course, parse_book_fields
from app.services.course_splitter import split_courses
from app.services.pdf_reader import read_pdf

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = REPO_ROOT / "samples"


def _load_course(filename: str, code_substring: str | None = None):
    pages = read_pdf((SAMPLES_DIR / filename).read_bytes())
    courses = split_courses(pages)
    if code_substring is None:
        assert len(courses) == 1
        return courses[0]
    matches = [c for c in courses if code_substring in c.course_code]
    assert len(matches) == 1, f"Expected 1 course matching {code_substring} in {filename}, got {len(matches)}"
    return matches[0]


def test_bpops103_quoted_author_not_swapped():
    """Bug 1: Title before quoted author name must not swap title and authors."""
    # Exact PDF text from samples/BPOPS103.pdf page 5:
    # 1. Computer fundamentals and programming in c, “Reema Thareja”, Oxford University, Second edition, 2017.
    course = _load_course("BPOPS103.pdf")
    books, warnings = extract_books_for_course(course)
    assert len(books) == 3

    tb = books[0]
    assert tb.type == "text"
    assert tb.title == "Computer fundamentals and programming in c"
    assert tb.authors == "Reema Thareja"
    assert tb.publisher == "Oxford University"
    assert tb.edition == "Second edition"
    assert tb.year == "2017"
    assert len(warnings) == 1
    assert "swapped" in warnings[0].lower()


def test_bphys102_solid_state_physics_not_empty():
    """Bug 2a: Title-first entry whose words are missing from NON_PERSON_WORDS must not blank fields."""
    # Exact PDF text from samples/BPHYS102.pdf page 3:
    # 1. Solid State Physics, S O Pillai, New Age International Private Limited, 8th Edition, 2018.
    b, warnings = parse_book_fields(
        "1. Solid State Physics, S O Pillai, New Age International Private Limited, 8th Edition, 2018.",
        "text",
    )
    assert b.title == "Solid State Physics"
    assert b.authors == "S O Pillai"
    assert b.publisher == "New Age International Private Limited"
    assert b.edition == "8th Edition"
    assert b.year == "2018"
    assert warnings == []


def test_bphys102_swapped_fields_editions_and_date_noise():
    """Bug 2b: Real BPHYS102.pdf entries must parse without empty/swapped fields, leaked dates, or stranded editions."""
    course = _load_course("BPHYS102.pdf")
    books, _ = extract_books_for_course(course)
    assert len(books) == 14

    # 1. Solid State Physics, S O Pillai, New Age International Private Limited, 8th Edition, 2018.
    assert books[0].title == "Solid State Physics"
    assert books[0].authors == "S O Pillai"
    assert books[0].publisher == "New Age International Private Limited"
    assert books[0].edition == "8th Edition"
    assert books[0].year == "2018"

    # 2. Engineering Physics by Gupta and Gour, Dhanpat Rai Publications, 2016 (Reprint).
    assert books[1].title == "Engineering Physics"
    assert books[1].authors == "Gupta and Gour"
    assert books[1].publisher == "Dhanpat Rai Publications"
    assert books[1].edition == "(Reprint)"
    assert books[1].year == "2016"

    # 3. A Textbook of Engineering Physics- M.N. Avadhanulu and P.G. Kshirsagar, 10th revised Ed, S. Chand. & Company Ltd, New Delhi.
    assert books[2].title == "A Textbook of Engineering Physics"
    assert books[2].authors == "M.N. Avadhanulu and P.G. Kshirsagar"
    assert books[2].publisher == "S. Chand. & Company Ltd, New Delhi"
    assert books[2].edition == "10th revised Ed"
    assert books[2].year == ""

    # 5. Lasers and Non Linear Optics, B B Loud, New age international, 2011 edition.
    assert books[4].title == "Lasers and Non Linear Optics"
    assert books[4].authors == "B B Loud"
    assert books[4].publisher == "New age international"
    assert books[4].year == "2011"
    assert "edition" not in books[4].publisher.lower()

    # 6. A Textbook of Engineering Physics by M.N. Avadhanulu, P G. Kshirsagar and T V S Arun Murthy, Eleventh edition, S Chand and Company Ltd. New Delhi-110055.
    assert books[5].title == "A Textbook of Engineering Physics"
    assert books[5].authors == "M.N. Avadhanulu, P G. Kshirsagar and T V S Arun Murthy"
    assert books[5].publisher == "S Chand and Company Ltd. New Delhi-110055"
    assert books[5].edition == "Eleventh edition"

    # 7. Quantum Computation and Quantum Information, Michael A. Nielsen & Isaac L. Chuang, Cambridge Universities Press, 2010 Edition.
    assert books[6].title == "Quantum Computation and Quantum Information"
    assert books[6].authors == "Michael A. Nielsen & Isaac L. Chuang"
    assert books[6].publisher == "Cambridge Universities Press"
    assert "16-2-2023" not in books[6].publisher
    assert "edition" not in books[6].publisher.lower()
    assert books[6].year == "2010"

    # 8. Quantum Computing, Vishal Sahani, McGraw Hill Education, 2007 Edition.
    assert books[7].publisher == "McGraw Hill Education"
    assert books[7].year == "2007"

    # 9. Quantum Computing – A Beginner’s Introduction, Parag K Lala, Indian Edition, Mc GrawHill, Reprint 2020.
    assert books[8].authors == "Parag K Lala"
    assert books[8].edition == "Indian Edition"
    assert "Indian Edition" not in books[8].publisher
    assert books[8].year == "2020"

    # 10. Engineering Physics, S P Basavaraj, 2005 Edition, Subhash Stores.
    assert books[9].publisher == "Subhash Stores"
    assert books[9].year == "2005"

    # 11. Physics for Animators, Michele Bousquet with Alejandro Garcia, CRC Press, Taylor & Francis, 2016.
    assert books[10].title == "Physics for Animators"
    assert books[10].authors == "Michele Bousquet with Alejandro Garcia"
    assert books[10].publisher == "CRC Press, Taylor & Francis"
    assert books[10].year == "2016"

    # 13. Statistical Physics: Berkely Physics Course, Volume 5, F. Reif, McGraw Hill.
    assert books[12].authors == "F. Reif"
    assert books[12].publisher == "McGraw Hill"
    assert "Statistical Physics" in books[12].title

    # 14. Introduction to Superconductivity, Michael Tinkham, McGraw Hill, INC, II Edition
    assert books[13].title == "Introduction to Superconductivity"
    assert books[13].authors == "Michael Tinkham"
    assert books[13].publisher == "McGraw Hill, INC"
    assert books[13].edition == "II Edition"


def test_books_column_header_not_extracted_as_book():
    """Bug 3: 'Books (Title of the Book/Name of the author/...)' column descriptor is skipped, not extracted."""
    for filename, expected_count in [
        ("BMATS101.pdf", 17),
        ("BMATS201.pdf", 12),
        ("BPHYS102.pdf", 14),
    ]:
        course = _load_course(filename)
        books, _ = extract_books_for_course(course)
        assert len(books) == expected_count, f"{filename}: got {len(books)} books, expected {expected_count}"
        assert all("title of the book" not in b.title.lower() for b in books), f"{filename}: leaked header row"


def test_bcs702_lowercase_edition_extracted():
    """Bug 4: Lowercase 'second edition' must be extracted into edition, not left in title."""
    # Exact PDF text from samples/7th sem syllabus.pdf pages 7-8:
    # 1. Peter S Pacheco, Matthew Malensek – An Introduction to Parallel Programming, second edition, Morgan Kauffman.
    course = _load_course("7th sem syllabus.pdf", "BCS702")
    books, _ = extract_books_for_course(course)
    tb1 = books[0]
    assert tb1.type == "text"
    assert tb1.authors == "Peter S Pacheco, Matthew Malensek"
    assert tb1.title == "An Introduction to Parallel Programming"
    assert tb1.edition == "second edition"
    assert tb1.publisher == "Morgan Kauffman"
    assert tb1.year == ""


def test_bcs702_ref3_dash_before_colon_not_left_in_title():
    """Item 2: Authors before en-dash must not split on a colon inside the title."""
    # Exact PDF text from samples/7th sem syllabus.pdf page 8:
    # 3. William Gropp, Ewing Lusk – Using MPI:Portable Parallel Programing, Third edition, Scientific and Engineering Computation
    course = _load_course("7th sem syllabus.pdf", "BCS702")
    books, _ = extract_books_for_course(course)
    ref3 = [b for b in books if b.type == "reference"][2]
    assert ref3.authors == "William Gropp, Ewing Lusk"
    assert ref3.title == "Using MPI:Portable Parallel Programing"
    assert ref3.edition == "Third edition"
    assert ref3.publisher == "Scientific and Engineering Computation"
    assert ref3.year == ""


def test_quoted_author_swap_emits_warning():
    """Item 3: Applying the quoted title/author swap must emit a warning."""
    b, warnings = parse_book_fields(
        '1. Computer fundamentals and programming in c, “Reema Thareja”, Oxford University, Second edition, 2017.',
        "text",
    )
    assert b.title == "Computer fundamentals and programming in c"
    assert b.authors == "Reema Thareja"
    assert warnings, "Expected warning when quoted title/author swap is applied"
    assert "swapped" in warnings[0].lower()


def test_bcsl657d_pdf_has_no_books_and_warns():
    """Bug 5: samples/6th sem syllabus.pdf page 49 lists only 4 URLs for BCSL657D, so 0 books + warning is correct."""
    course = _load_course("6th sem syllabus.pdf", "BCSL657D")
    books, warnings = extract_books_for_course(course)
    assert books == []
    assert any("no books found" in w.lower() for w in warnings)


def test_bcs601_multiple_publishers_not_left_in_title():
    """Bug 6: Trailing known publishers (e.g. 'Morgan Kaufmann, Elsevier') must all go to publisher, not title."""
    # Exact PDF text from samples/6th sem syllabus.pdf page 5:
    # 1. Kai Hwang, Geoffrey C Fox, and Jack J Dongarra, Distributed and Cloud Computing, Morgan Kaufmann, Elsevier 2012
    # 2. Dan C. Marinescu, Cloud Computing Theory and Practice, Morgan Kaufmann, 2nd Edition, Elsevier 2018
    course = _load_course("6th sem syllabus.pdf", "BCS601")
    books, _ = extract_books_for_course(course)

    tb1 = books[0]
    assert tb1.authors == "Kai Hwang, Geoffrey C Fox, and Jack J Dongarra"
    assert tb1.title == "Distributed and Cloud Computing"
    assert tb1.publisher == "Morgan Kaufmann, Elsevier"
    assert tb1.edition == ""
    assert tb1.year == "2012"

    tb2 = books[1]
    assert tb2.authors == "Dan C. Marinescu"
    assert tb2.title == "Cloud Computing Theory and Practice"
    assert tb2.publisher == "Morgan Kaufmann, Elsevier"
    assert tb2.edition == "2nd Edition"
    assert tb2.year == "2018"


def test_uncertain_parse_emits_warning_instead_of_guessing():
    """When all comma-separated segments look like person names, emit a warning instead of blanking silently."""
    b, warnings = parse_book_fields("1. Alice Carter, Bob Miller, Carol Davis.", "text")
    assert warnings, "Expected warning for ambiguous all-name entry"
    assert not (b.title == "" and b.authors == "" and b.publisher == "")


def test_bches102_spaceless_pdf_not_regressed_to_garbled_books():
    """Spaceless BCHES102.pdf must still yield 0 books instead of garbled spaceless rows."""
    course = _load_course("BCHES102.pdf")
    books, warnings = extract_books_for_course(course)
    assert books == []
    assert any("no 'suggested learning resources'" in w.lower() for w in warnings)
