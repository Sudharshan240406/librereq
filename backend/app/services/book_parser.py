import re
from typing import List, Tuple, Dict, Any, Optional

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
    r'^\d{1,2}\s*$',             # isolated page numbers like "1", "3", "4"
    r'^\d{8}\s*$',               # date stamps like "12082024"
    r'^\d{1,2}\s+\d{8}\s*$',     # e.g. "3 12082024"
    r'^\d{8}\s+\d{1,2}\s*$',
    r'^.*12082024.*$',           # VTU print timestamp in footers
    r'^mkv-template.*$',
    r'^[\s\"“”’\'\-–—]+$',       # Isolated punctuation/quotes/dashes lines
]

# Known word abbreviations that keep their trailing period
KNOWN_ABBREVIATIONS = {
    "jr", "sr", "inc", "ltd", "pvt", "co", "corp",
    "univ", "dept", "mr", "mrs", "dr", "prof"
}

# Common title words that cannot be part of a person name list
NON_PERSON_WORDS = {
    'software', 'hardware', 'engineering', 'system', 'systems', 'principles', 'principle',
    'practice', 'practices', 'introduction', 'introductory', 'theory', 'computer', 'computers',
    'computation', 'computational', 'computability', 'science', 'sciences', 'technology',
    'management', 'applications', 'application', 'programming', 'studies', 'study',
    'environment', 'environmental', 'waste', 'e-waste', 'networks', 'network', 'networking',
    'data', 'database', 'databases', 'analytics', 'algorithms', 'algorithm', 'algorithmic',
    'design', 'intelligence', 'artificial', 'operating', 'concepts', 'concept', 'discrete',
    'mathematics', 'mathematical', 'linear', 'algebra', 'calculus', 'handbook', 'guide',
    'complete', 'reference', 'volume', 'vol', 'edition', 'chapter', 'module', 'textbook',
    'book', 'books', 'automata', 'complexity', 'formal', 'languages', 'language', 'world',
    'wide', 'web', 'graphics', 'opengl', 'unix', 'linux', 'shell', 'scripting', 'distributed',
    'crisis', 'cure', 'elements', 'implications', 'regulations', 'india', 'current', 'global',
    'best', 'earth', 'ecology', 'practical', 'approach', 'models'
}


def is_person_name_token(w: str) -> bool:
    """Checks if a single word/token matches person name patterns."""
    w_clean = re.sub(r'^[\s,;:\"“”’\'()\[\]]+|[\s,;:\"“”’\'()\[\]]+$', '', w)
    if not w_clean:
        return True
    if w_clean.lower() in NON_PERSON_WORDS:
        return False
    # Initials or dotted initials like 'L.', 'S.', 'M.G.', 'R.E.', 'K.L.P.'
    if re.match(r'^[A-Z](\.[A-Z])*\.?$', w_clean):
        return True
    # Honorifics with attached name like 'Dr.Anoop' or 'Dr.'
    if re.match(r'^(?:Dr|Prof|Mr|Mrs|Ms)\.?[A-Z]?[a-z]*$', w_clean, re.IGNORECASE):
        return True
    # Conjunctions
    if re.match(r'^(?:and|&)$', w_clean, re.IGNORECASE):
        return True
    # Name particles
    if re.match(r'^(?:van|von|de|da|der|del|la|le|al|bin)$', w_clean, re.IGNORECASE):
        return True
    # Suffixes
    if re.match(r'^(?:Jr|Sr|II|III|IV)\.?$', w_clean, re.IGNORECASE):
        return True
    # Capitalized names: 'Bob', 'Hughes', 'O\'Connor', 'Smith-Jones'
    if re.match(r'^[A-Z][a-z]+(?:\'[A-Za-z]+)?(?:-[A-Z][a-z]+)?$', w_clean):
        return True
    return False


def is_person_name_list(text: str) -> bool:
    """Checks if text consists entirely of person names (including multiple authors)."""
    text = clean_delimiters(text)
    if not text:
        return False
    tokens = re.findall(r'[A-Za-z0-9\.\'\-]+|&', text)
    if not tokens:
        return False
    has_alpha = False
    for t in tokens:
        if not is_person_name_token(t):
            return False
        if re.search(r'[A-Za-z]', t):
            has_alpha = True
    return has_alpha


def clean_delimiters(s: str) -> str:
    """
    Strips leading and trailing delimiter characters (quotes, commas, colons,
    outer hyphens, outer dashes, and whitespace) while carefully preserving:
    1. Internal hyphens and dashes (e.g., 'Tata McGraw – Hill').
    2. Abbreviation and initial periods (e.g., 'Jr.', 'R.E.', 'Johri R.', 'Inc.').
    """
    if not s:
        return ""
    # Strip leading quotes, commas, colons, hyphens, dashes, and whitespace
    s = re.sub(r'^[\s,;:\"“”’\'\-–—]+', '', s)
    # Strip trailing quotes, commas, colons, semicolons, hyphens, dashes, and whitespace
    s = re.sub(r'[\s,;:\"“”’\'\-–—]+$', '', s)

    # Strip sentence-ending period only if NOT an abbreviation or initial
    while s.endswith('.'):
        m = re.search(r'(\b[A-Za-z]+)\.$', s)
        if m:
            word = m.group(1)
            # If single letter (initial) or recognized abbreviation, keep it
            if len(word) == 1 or word.lower() in KNOWN_ABBREVIATIONS:
                break
        s = s[:-1].strip()
        s = re.sub(r'[\s,;:\"“”’\'\-–—]+$', '', s)

    return s.strip()


def validate_book_safety(book: Book, raw_entry: str) -> List[str]:
    """
    Enforces safety checks on parsed fields:
    - Every parsed field must start and end on a word boundary in raw entry text.
    - A publisher must not be only a year; a year must be 4 digits.
    - Title or authors empty => warn.
    Never crashes; returns a list of warning strings.
    """
    warnings = []

    # 1. Title or authors empty
    if not book.title.strip() or not book.authors.strip():
        warnings.append(f"Entry may be mis-parsed (empty title or authors): {raw_entry}")

    # 2. Publisher must not be only a year
    if book.publisher.strip() and re.match(r'^\d{4}$', book.publisher.strip()):
        warnings.append(f"Entry may be mis-parsed (publisher is only a year '{book.publisher}'): {raw_entry}")

    # 3. Year must be 4 digits if present
    if book.year.strip() and not re.match(r'^\d{4}$', book.year.strip()):
        warnings.append(f"Entry may be mis-parsed (year '{book.year}' is not 4 digits): {raw_entry}")

    # 4. Word boundary check: every non-empty field must start and end on a word boundary
    norm_raw = re.sub(r'[\"“”’\']', '"', raw_entry)
    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        if not fval or len(fval.strip()) < 2:
            continue
        norm_val = re.sub(r'[\"“”’\']', '"', fval.strip())
        pos = norm_raw.find(norm_val)
        if pos != -1:
            if pos > 0 and norm_raw[pos - 1].isalnum():
                warnings.append(f"Entry may be mis-parsed ('{fname}' does not start on word boundary): {raw_entry}")
            end_pos = pos + len(norm_val)
            if end_pos < len(norm_raw) and norm_raw[end_pos].isalnum():
                warnings.append(f"Entry may be mis-parsed ('{fname}' does not end on word boundary): {raw_entry}")

    # 5. Authors may be inside the title check:
    # If a title still contains a person-name list followed by a colon at its start,
    # or the authors field is empty while the title contains a colon.
    if ":" in book.title:
        title_colon_left = book.title.split(":", 1)[0].strip()
        if (not book.authors.strip()) or is_person_name_list(title_colon_left):
            warnings.append(f"Authors may be inside the title: {raw_entry}")

    return warnings


def parse_book_fields(raw_entry: str, book_type: str = "text") -> Tuple[Book, List[str]]:
    """
    Parses a raw rejoined book text string into title, authors, publisher, edition, year, and type.
    Rule 5: 'A missing part stays "" - NEVER guess or invent. Copy text exactly as written.'
    Returns (Book, warnings_list).
    """
    cleaned = raw_entry.strip()
    # Strip leading entry number like "1.", "1)", "[1]"
    cleaned = re.sub(r'^\s*\[?\d+[\.\)\]]\s*', '', cleaned).strip()

    title = ""
    authors = ""
    publisher = ""
    edition = ""
    year = ""

    # 1. Extract Year (4-digit year 19xx or 20xx)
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
    # Handles titles with space before following comma (e.g. “Environmental Studies” , )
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

        book = Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )
        warnings = validate_book_safety(book, raw_entry)
        return book, warnings

    # 4. Check for Author: Title pattern (colon)
    # The rule for the "Authors: Title, ..." format is: the colon that ends a list of person names
    # (initials, capitalised names, "and", "&", commas) separates authors from title, even when
    # the list has several names.
    if ":" in cleaned:
        colon_pos = cleaned.find(":")
        cand_authors = clean_delimiters(cleaned[:colon_pos])
        cand_rest = clean_delimiters(cleaned[colon_pos + 1:])

        if is_person_name_list(cand_authors) and cand_rest:
            authors = cand_authors
            rest_parts = [clean_delimiters(p) for p in cand_rest.split(",") if clean_delimiters(p)]
            if len(rest_parts) >= 2:
                title = rest_parts[0]
                publisher = ", ".join(rest_parts[1:])
            elif len(rest_parts) == 1:
                title = rest_parts[0]
            book = Book(
                title=clean_delimiters(title),
                authors=clean_delimiters(authors),
                publisher=clean_delimiters(publisher),
                edition=edition,
                year=year,
                type=book_type  # type: ignore[arg-type]
            )
            warnings = validate_book_safety(book, raw_entry)
            return book, warnings

        # Case where author precedes comma, followed by title containing colon:
        # e.g. "Johri R., E-waste: implications, regulations..."
        comma_before_colon = re.search(r'^([^,]+?),\s*([^:]+:\s*.+)$', cleaned)
        if comma_before_colon:
            left_cand = comma_before_colon.group(1).strip()
            right_cand = comma_before_colon.group(2).strip()
            if is_person_name_list(left_cand):
                cand_parts = [clean_delimiters(p) for p in right_cand.split(",") if clean_delimiters(p)]
                if len(cand_parts) >= 3:
                    authors = left_cand
                    title = ", ".join(cand_parts[:-2])
                    publisher = ", ".join(cand_parts[-2:])
                    book = Book(
                        title=clean_delimiters(title),
                        authors=clean_delimiters(authors),
                        publisher=clean_delimiters(publisher),
                        edition=edition,
                        year=year,
                        type=book_type  # type: ignore[arg-type]
                    )
                    warnings = validate_book_safety(book, raw_entry)
                    return book, warnings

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
        book = Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )
        warnings = validate_book_safety(book, raw_entry)
        return book, warnings

    # 6. General comma-separated parsing
    cleaned = clean_delimiters(cleaned)
    parts = [clean_delimiters(p) for p in cleaned.split(",") if clean_delimiters(p)]

    # Recombine known publisher suffix tokens
    if len(parts) >= 2:
        last = parts[-1].strip()
        second_last = parts[-2].strip()
        if last.lower() in ["inc", "inc.", "new delhi", "mangalore", "limited", "pvt. ltd.", "pvt. ltd", "singapur"]:
            parts = parts[:-2] + [f"{second_last}, {last}"]

    # Case: Hester R.E., and Harrison R.M, Electronic Waste Management. Science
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

    book = Book(
        title=clean_delimiters(title),
        authors=clean_delimiters(authors),
        publisher=clean_delimiters(publisher),
        edition=edition,
        year=year,
        type=book_type  # type: ignore[arg-type]
    )
    warnings = validate_book_safety(book, raw_entry)
    return book, warnings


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
        book, entry_warnings = parse_book_fields(raw_text, book_type=b_type)
        books.append(book)
        warnings.extend(entry_warnings)

    return books, warnings
