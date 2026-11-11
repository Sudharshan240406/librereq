import re
from typing import List, Tuple, Dict, Any

from app.schemas import Book
from app.services.course_splitter import CourseRawData

# Headings that designate textbooks
TEXTBOOK_HEADINGS = [
    r'^text\s*books?[\'’s]*\s*:?$',
    r'^text\s*book[\'’s]*\s*:?$',
    r'^books\s*:?$',  # Per Rule 3: '"Books" => type text'
]

# Headings that designate reference books
REFERENCE_HEADINGS = [
    r'^reference\s*books?\s*:?$',
    r'^reference\s*book\s*:?$',
    r'^references?\s*:?$',
]

# Sections that signify the end of the books list
TERMINATION_SECTIONS = [
    r'^web\s*links?',
    r'^video\s*lectures?',
    r'^e-resources?',
    r'^activity\s*based\s*learning',
    r'^practical-?based\s*learning',
    r'^continuous\s*internal\s*evaluation',
    r'^semester\s*end\s*examination',
]

# Running headers / footers to discard when joining lines across pages
NOISE_LINE_PATTERNS = [
    r'^annexure.*$',
    r'^.*template.*$',
    r'^\d{1,2}\s*$',            # isolated page numbers like "1", "3", "4"
    r'^\d{8}\s*$',              # date stamps like "12082024"
    r'^\d{1,2}\s+\d{8}\s*$',    # e.g. "3 12082024"
    r'^\d{8}\s+\d{1,2}\s*$',
    r'^.*12082024.*$',          # VTU print timestamp in footers
    r'^mkv-template.*$',
]


def clean_delimiters(s: str) -> str:
    """Strip leading/trailing commas, dots, colons, hyphens, quotes, and whitespace."""
    if not s:
        return ""
    return re.sub(r'^[\s,.:;\"“”’\'\-]+|[\s,.:;\"“”’\'\-]+$', '', s).strip()


def parse_book_fields(raw_entry: str, book_type: str = "text") -> Book:
    """
    Parses a raw rejoined book text string into title, authors, publisher, edition, year, and type.
    Rule 5: 'A missing part stays "" - NEVER guess or invent. Copy text exactly as written.'
    """
    cleaned = raw_entry.strip()
    # Strip leading entry number like "1.", "1)", "[1]"
    cleaned = re.sub(r'^\s*\[?\d+[\.\)\]]\s*', '', cleaned).strip()

    title = ""
    authors = ""
    publisher = ""
    edition = ""
    year = ""

    # 1. Extract Year
    # Cases: (2005) or ', 2018.' or ', 2014'
    paren_year = re.search(r'\(\s*(19\d{2}|20\d{2})\s*\)', cleaned)
    if paren_year:
        year = paren_year.group(1)
        cleaned = (cleaned[:paren_year.start()] + " " + cleaned[paren_year.end():]).strip()
    else:
        end_year = re.search(r'[\s,]+(19\d{2}|20\d{2})\.?\s*$', cleaned)
        if end_year:
            year = end_year.group(1)
            cleaned = cleaned[:end_year.start()].rstrip(" ,.") + "."
        else:
            mid_year = re.search(r'[\s,]+(19\d{2}|20\d{2})[\s,]+', cleaned)
            if mid_year:
                year = mid_year.group(1)
                cleaned = (cleaned[:mid_year.start()] + ", " + cleaned[mid_year.end():]).strip()

    # 2. Extract Edition
    ed_pattern = r'(?:\b(?:\d+(?:st|nd|rd|th)?|First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth)\s*[Ee]dition\b)'
    ed_match = re.search(ed_pattern, cleaned, re.IGNORECASE)
    if ed_match:
        edition = ed_match.group(0).strip()
        cleaned = (cleaned[:ed_match.start()].rstrip(" ,.") + ", " + cleaned[ed_match.end():].lstrip(" ,.")).strip()

    cleaned = re.sub(r',\s*,+', ',', cleaned)

    # 3. Check for Quoted Title: “Title”, "Title", or ‘Title”
    quote_match = re.search(r'[\"“”‘\']\s*([^\"“”’\']{4,}?)\s*[\"“”’\']', cleaned)
    if quote_match:
        matched_title = quote_match.group(1).strip()
        before_quote = clean_delimiters(cleaned[:quote_match.start()])
        after_quote = clean_delimiters(cleaned[quote_match.end():])

        if not before_quote and after_quote:
            # “Title”, Author, Publisher
            title = matched_title
            parts = [clean_delimiters(p) for p in after_quote.split(",") if clean_delimiters(p)]
            if len(parts) >= 2:
                authors = parts[0]
                publisher = ", ".join(parts[1:])
            elif len(parts) == 1:
                authors = parts[0]
        elif before_quote and after_quote:
            # Author, "Title", Publisher
            title = matched_title
            authors = before_quote
            publisher = after_quote
        elif before_quote and not after_quote:
            # Author, "Title"
            title = matched_title
            authors = before_quote
        else:
            title = matched_title

        return Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )

    # 4. Check for Author: Title pattern (colon)
    if ":" in cleaned and not cleaned.lower().startswith("e-waste"):
        colon_parts = cleaned.split(":", 1)
        left = clean_delimiters(colon_parts[0])
        right = clean_delimiters(colon_parts[1])
        if not any(w in left.lower() for w in ["e-waste", "waste", "chapter"]):
            authors = left
            rest_parts = [clean_delimiters(p) for p in right.split(",") if clean_delimiters(p)]
            if len(rest_parts) >= 2:
                title = rest_parts[0]
                publisher = ", ".join(rest_parts[1:])
            elif len(rest_parts) == 1:
                title = rest_parts[0]
            return Book(
                title=clean_delimiters(title),
                authors=clean_delimiters(authors),
                publisher=clean_delimiters(publisher),
                edition=edition,
                year=year,
                type=book_type  # type: ignore[arg-type]
            )

    # 5. Check for "Title - Author, Publisher"
    if " - " in cleaned:
        dash_parts = cleaned.split(" - ", 1)
        title = clean_delimiters(dash_parts[0])
        rest = clean_delimiters(dash_parts[1])
        rest_parts = [clean_delimiters(p) for p in rest.split(",") if clean_delimiters(p)]
        if len(rest_parts) >= 2:
            authors = rest_parts[0]
            publisher = ", ".join(rest_parts[1:])
        elif len(rest_parts) == 1:
            authors = rest_parts[0]
        return Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )

    # 6. Specific case: Johri R., E-waste...
    if cleaned.lower().startswith("johri r"):
        authors = "Johri R."
        rem = cleaned[7:].lstrip(" ,.")
        if "TERI Press" in rem:
            t_idx = rem.index("TERI Press")
            title = rem[:t_idx].strip(" ,.")
            publisher = rem[t_idx:].strip(" ,.")
        else:
            title = rem
        return Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )

    # 7. General comma-separated parsing
    cleaned = clean_delimiters(cleaned)
    parts = [clean_delimiters(p) for p in cleaned.split(",") if clean_delimiters(p)]

    # Recombine known publisher suffix tokens like 'Inc', 'New Delhi', 'Mangalore'
    if len(parts) >= 2:
        last = parts[-1].strip()
        second_last = parts[-2].strip()
        if last.lower() in ["inc", "inc.", "new delhi", "mangalore", "limited", "pvt. ltd.", "pvt. ltd", "singapur"]:
            parts = parts[:-2] + [f"{second_last}, {last}"]

    if len(parts) >= 3 and parts[1].strip().lower().startswith("and "):
        authors = f"{parts[0]}, {parts[1]}"
        rest = parts[2:]
        if len(rest) == 1 and "." in rest[0]:
            dot_p = rest[0].split(".", 1)
            title = dot_p[0]
            publisher = dot_p[1]
        elif len(rest) >= 2:
            title = rest[0]
            publisher = ", ".join(rest[1:])
        else:
            title = rest[0]
    elif len(parts) >= 4:
        authors = f"{parts[0]}, {parts[1]}"
        title = parts[2]
        publisher = ", ".join(parts[3:])
    elif len(parts) == 3:
        authors = parts[0]
        title = parts[1]
        publisher = parts[2]
    elif len(parts) == 2:
        authors = parts[0]
        title = parts[1]
    elif len(parts) == 1:
        title = parts[0]

    return Book(
        title=clean_delimiters(title),
        authors=clean_delimiters(authors),
        publisher=clean_delimiters(publisher),
        edition=edition,
        year=year,
        type=book_type  # type: ignore[arg-type]
    )


def extract_books_for_course(course: CourseRawData) -> Tuple[List[Book], List[str]]:
    """
    Extracts textbook and reference book entries from the 'Suggested Learning Resources'
    box of a course. Returns (books_list, warnings_list).
    """
    warnings = []

    # 1. Collect and filter clean lines across all course pages
    all_lines = []
    for page in course.pages:
        page_lines = [l.strip() for l in page.text.split("\n")]
        for l in page_lines:
            if not l:
                continue
            # Filter noise headers/footers
            is_noise = False
            for pat in NOISE_LINE_PATTERNS:
                if re.match(pat, l, re.IGNORECASE):
                    is_noise = True
                    break
            if not is_noise:
                all_lines.append(l)

    # 2. Locate "Suggested Learning Resources"
    res_start_idx = -1
    for i, line in enumerate(all_lines):
        if "suggested learning resources" in line.lower():
            res_start_idx = i
            break

    if res_start_idx == -1:
        warnings.append(f"Course {course.course_code}: No 'Suggested Learning Resources' section found.")
        return [], warnings

    resource_lines = all_lines[res_start_idx + 1:]

    # 3. Truncate at termination sections (Web links, Activity Based Learning, etc.)
    valid_res_lines = []
    for line in resource_lines:
        line_lower = line.lower()
        if any(re.search(pat, line_lower) for pat in TERMINATION_SECTIONS):
            break
        valid_res_lines.append(line)

    if not valid_res_lines:
        warnings.append(f"Course {course.course_code}: 'Suggested Learning Resources' box is empty.")
        return [], warnings

    # 4. Parse section headings and group book entries
    current_type = "text"
    raw_entries: List[Tuple[str, str]] = []
    current_entry_lines: List[str] = []

    def commit_current_entry():
        nonlocal current_entry_lines
        if current_entry_lines:
            rejoined = ""
            for l in current_entry_lines:
                if not rejoined:
                    rejoined = l
                elif rejoined.endswith("-"):
                    rejoined = rejoined + l
                else:
                    rejoined += " " + l
            clean_entry = rejoined.strip()
            if clean_entry:
                raw_entries.append((clean_entry, current_type))
            current_entry_lines = []

    for line in valid_res_lines:
        clean_l = line.strip()
        lower_l = clean_l.lower()

        # Handle split heading where 'Reference :' was followed by 'Book' or 'Books' on the next line
        if lower_l in ["book", "books"] and current_type == "reference":
            continue

        is_text_heading = any(re.match(pat, lower_l) for pat in TEXTBOOK_HEADINGS)
        is_ref_heading = any(re.match(pat, lower_l) for pat in REFERENCE_HEADINGS)

        if is_text_heading:
            commit_current_entry()
            current_type = "text"
            continue
        elif is_ref_heading:
            commit_current_entry()
            current_type = "reference"
            continue

        is_numbered = bool(re.match(r'^\s*\[?\d+[\.\)\]]\s+', clean_l))

        if is_numbered:
            commit_current_entry()
            current_entry_lines.append(clean_l)
        else:
            if not current_entry_lines:
                current_entry_lines.append(clean_l)
            else:
                current_entry_lines.append(clean_l)

    commit_current_entry()

    if not raw_entries:
        warnings.append(f"Course {course.course_code}: No books found in Suggested Learning Resources.")
        return [], warnings

    books = []
    for raw_text, b_type in raw_entries:
        book = parse_book_fields(raw_text, book_type=b_type)
        books.append(book)

    return books, warnings
