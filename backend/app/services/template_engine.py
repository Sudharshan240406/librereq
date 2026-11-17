import json
from pathlib import Path
from typing import Dict, Any, List, Optional

from app.config import TEMPLATE_DIR, CLASS_STRENGTH, COPIES_TEXT, COPIES_REFERENCE, DEPARTMENT_NAME
from app.schemas import Course, Book


class IndentTemplate:
    """Loads and encapsulates Books Indent template specifications."""

    def __init__(self, template_data: Dict[str, Any]):
        self.data = template_data
        self.name = template_data.get("name", "ksit_books_indent")
        self.page_setup = template_data.get("page_setup", {})
        self.fonts = template_data.get("fonts", {})
        self.title_rows = template_data.get("title_rows", [])
        self.department_line = template_data.get("department_line", {})
        self.banners = template_data.get("banners", [])
        self.header_rows = template_data.get("header_rows", {})
        self.columns = template_data.get("columns", [])
        self.data_start_row = template_data.get("data_start_row", 8)
        self.signature_row = template_data.get("signature_row", {})

    @classmethod
    def load(cls, template_name: str = "ksit_books_indent") -> "IndentTemplate":
        """Loads a template JSON by name from the templates directory."""
        template_file = TEMPLATE_DIR / f"{template_name}.json"
        if not template_file.exists():
            raise FileNotFoundError(f"Template file not found: {template_file}")
        with open(template_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(data)


def format_pub_ed_year(book: Book) -> str:
    """
    Formats column D: 'Publisher, Edition, Year'.
    Missing parts are omitted, never guessed. Non-empty parts joined by ', '.
    E.g. publisher 'Science' + year '2009' => 'Science, 2009'.
    """
    parts = []
    if book.publisher and book.publisher.strip():
        parts.append(book.publisher.strip())
    if book.edition and book.edition.strip():
        parts.append(book.edition.strip())
    if book.year and book.year.strip():
        parts.append(book.year.strip())
    return ", ".join(parts)


def prepare_indent_rows(
    courses: List[Course],
    semester: str,
    class_strength: Optional[int] = None,
    copies_text: Optional[int] = None,
    copies_reference: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Prepares flat row data from extracted courses adhering to column rules:
    - Order inside each course: textbooks first, then references.
    - Continuous Sl No 1..N across all courses in syllabus order.
    - Exact text copying without typo correction.
    - Column rules strictly respected.
    """
    strength = class_strength if class_strength is not None else CLASS_STRENGTH
    c_text = copies_text if copies_text is not None else COPIES_TEXT
    c_ref = copies_reference if copies_reference is not None else COPIES_REFERENCE

    rows: List[Dict[str, Any]] = []
    sl_no = 1

    for course in courses:
        # Sort books inside course: textbooks first, then references, preserving original order within each type
        textbooks = [b for b in course.books if b.type == "text"]
        refbooks = [b for b in course.books if b.type == "reference"]
        ordered_books = textbooks + refbooks

        for book in ordered_books:
            # E: 'Text book' or 'Reference'
            book_type_label = "Text book" if book.type == "text" else "Reference"

            # F: '{semester} Sem ({class_strength})'
            course_sem = course.semester if course.semester else semester
            sem_strength = f"{course_sem} Sem ({strength})"

            # G: No. of Copies Requested
            if book.type == "text":
                copies_req = str(c_text) if c_text is not None else ""
            else:
                copies_req = str(c_ref) if c_ref is not None else ""

            row_dict = {
                "sl_no": sl_no,
                "title": book.title,
                "authors": book.authors,
                "pub_ed_year": format_pub_ed_year(book),
                "book_type": book_type_label,
                "sem_strength": sem_strength,
                "copies_requested": copies_req,
                "copies_available": "",
                "issue_book_bank": "",
                "rec_librarian": "",
                "rec_principal": "",
                "course_code": course.course_code,
                "raw_type": book.type,
            }
            rows.append(row_dict)
            sl_no += 1

    return rows
