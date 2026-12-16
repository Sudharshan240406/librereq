from app.services.course_splitter import CourseRawData, PageData
from app.services.book_parser import (
    extract_books_for_course,
    parse_book_fields,
    strip_footer_stamps,
)


def _make_course(code: str, lines: list[str]) -> CourseRawData:
    text = "\n".join(["Suggested Learning Resources:"] + lines)
    return CourseRawData(
        course_code=code,
        course_title="Audit Course",
        semester="VI",
        start_page=1,
        end_page=1,
        pages=[PageData(page_number=1, text=text)],
        warnings=[],
    )


def test_numbered_bulleted_and_inline_headings():
    course = _make_course(
        "BIS654C",
        [
            "TEXT BOOK 1. Prasanna Kumar Dixit, Android, Vikas Publishing House Private Ltd., Noida, 2014",
            "2. REFERENCE BOOKS",
            "1. Thomas Erl, Cloud Computing: Concepts, Technology & Architecture, Pearson, 2013.",
            "3) Web links",
            "1. https://example.com/ignored",
        ],
    )
    books, warnings = extract_books_for_course(course)
    assert len(books) == 2
    assert books[0].type == "text"
    assert books[0].authors == "Prasanna Kumar Dixit"
    assert books[0].title == "Android"
    assert books[1].type == "reference"
    assert books[1].authors == "Thomas Erl"
    assert warnings == []


def test_link_list_and_footer_stamps_dropped():
    course = _make_course(
        "BCSL657D",
        [
            "1. TEXT BOOKS",
            "1. Gene Kim, The Phoenix Project, IT Revolution Press, 2018.",
            "● https://www.geeksforgeeks.org/devops-tutorial/ ● https://www.javatpoint.com/devops ● https://www.youtube.com/watch?v=2N-59wUIPVI @#@11012025",
            "2. T V Geetha, Understanding Natural Language Processing, Pearson, @#@11012025, 2024.",
        ],
    )
    books, warnings = extract_books_for_course(course)
    assert len(books) == 2
    assert "@#@11012025" not in books[1].publisher
    assert books[1].publisher == "Pearson"
    assert strip_footer_stamps("Pearson @#@11012025") == "Pearson"
    assert warnings == []


def test_quotes_with_apostrophe_and_unclosed_quote():
    # Apostrophe inside double quotes must not prematurely close the quote
    b1, w1 = parse_book_fields('4. Seymour Lipschutz, “Data Structures Schaum’s Outlines”, Revised, McGraw-Hill, 1st Edition, 2014.', "reference")
    assert b1.authors == "Seymour Lipschutz"
    assert b1.title == "Data Structures Schaum’s Outlines"
    assert "McGraw-Hill" in b1.publisher
    assert w1 == []

    # Unclosed opening quote on title-first entry with multiple comma-separated authors
    b2, _ = parse_book_fields('2. “Database Systems: The Complete Book Hector Garcia- Molina, JeffreyD.Ullman, Jennifer Widom, Second Edition Pearson Education 2001.', "reference")
    assert "Jennifer Widom" in b2.authors
    assert "Database Systems" in b2.title


def test_title_first_and_by_authors_patterns():
    b1, _ = parse_book_fields("1. Introduction to the Design and Analysis of Algorithms, By Anany Levitin, 3rd Edition (Indian), 2017, Pearson.", "text")
    assert b1.authors == "Anany Levitin"
    assert b1.title == "Introduction to the Design and Analysis of Algorithms"
    assert b1.publisher == "Pearson"

    b2, _ = parse_book_fields("1. Computer Algorithms/C++, Ellis Horowitz, SatrajSahni and Rajasekaran, 2nd Edition, 2014, Universities Press.", "reference")
    assert b2.authors == "Ellis Horowitz, SatrajSahni and Rajasekaran"
    assert b2.title == "Computer Algorithms/C++"
    assert b2.publisher == "Universities Press"

    b3, _ = parse_book_fields("1. Compilers: Principles, Techniques, and Tools, A. Aho, M. Lam, R. Sethi, and J. Ullman, Pearson, 2nd Edition", "text")
    assert "A. Aho" in b3.authors
    assert b3.title == "Compilers: Principles, Techniques, and Tools"
    assert b3.publisher == "Pearson"

    b4, _ = parse_book_fields("1. Modern Generative AI, with ChatGPT and OpenAI Models, by Valentina Alto, Packt Publishing Ltd., 2023.", "text")
    assert b4.authors == "Valentina Alto"
    assert "Modern Generative AI" in b4.title
    assert "Packt" in b4.publisher


def test_endash_authors_title_and_multi_author_case7b():
    b1, _ = parse_book_fields("1. Peter S Pacheco, Matthew Malensek – An Introduction to Parallel Programming, second edition, Morgan Kauffman", "text")
    assert b1.authors == "Peter S Pacheco, Matthew Malensek"
    assert "An Introduction to Parallel Programming" in b1.title
    assert b1.publisher == "Morgan Kauffman"

    b2, _ = parse_book_fields("2. Michael J Quinn – Parallel Programming in C with MPI and OpenMp, McGrawHill", "text")
    assert b2.authors == "Michael J Quinn"
    assert b2.title == "Parallel Programming in C with MPI and OpenMp"
    assert b2.publisher == "McGrawHill"

    b3, _ = parse_book_fields("1. Stuart Rusell, Peter Norving, Artificial Intelligence: A Modern Approach, 2nd Edition, Pearson Education", "reference")
    assert b3.authors == "Stuart Rusell, Peter Norving"
    assert b3.title == "Artificial Intelligence: A Modern Approach"
    assert b3.publisher == "Pearson Education"


def test_missing_comma_publisher_and_title_publisher_no_author():
    b1, w1 = parse_book_fields("1. Rajkumar Buyya, Christian Vecchiola, and Thamrai Selvi, Mastering Cloud Computing McGraw Hill Education, 1st Edition, 2017", "text")
    assert b1.authors == "Rajkumar Buyya, Christian Vecchiola, and Thamrai Selvi"
    assert b1.title == "Mastering Cloud Computing"
    assert b1.publisher == "McGraw Hill Education"
    assert b1.edition == "1st Edition"
    assert b1.year == "2017"
    assert w1 == []

    b2, _ = parse_book_fields("4. AI Engineering, O'Reilly Media, 2025", "reference")
    assert b2.authors == ""
    assert b2.title == "AI Engineering"
    assert b2.publisher == "O'Reilly Media"
    assert b2.year == "2025"


def test_non_book_resources_plain_merged_warnings_no_jargon():
    course = _make_course(
        "BCS601",
        [
            "1. TEXT BOOKS",
            "1. Rajkumar Buyya, Christian Vecchiola, and Thamrai Selvi, Mastering Cloud Computing McGraw Hill Education, 1st Edition, 2017",
            "2. Thomas Erl, Cloud Computing, Pearson, 2013.",
            "3. Google Cloud Teaching Resources – LMS [for practical component]",
            "4. AWS Cloud Developing – AWS Academy Courses [for practical component]",
        ],
    )
    books, warnings = extract_books_for_course(course)
    assert len(books) == 4
    assert len(warnings) == 2
    assert warnings[0].startswith("BCS601, text book 3: this may not be a book. Syllabus text: ")
    assert warnings[1].startswith("BCS601, text book 4: this may not be a book. Syllabus text: ")
    for w in warnings:
        assert "mis-parsed" not in w.lower()
        assert "boundary" not in w.lower()
