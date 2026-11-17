import re
from typing import List, Tuple, Dict, Any, Optional

from app.schemas import Book
from app.services.course_splitter import CourseRawData

# Headings that designate textbooks
TEXTBOOK_HEADINGS = [
    r'^text\s*books?[\'’s]*\s*(?:/\s*manuals?)?\s*:?$',
    r'^text\s*book[\'’s]*\s*(?:/\s*manuals?)?\s*:?$',
    r'^books\s*:?$',  # Per Rule 3: '"Books" => type text'
]

# Headings that designate reference books
REFERENCE_HEADINGS = [
    r'^reference\s*books?\s*(?:/\s*manuals?)?\s*:?$',
    r'^reference\s*book\s*(?:/\s*manuals?)?\s*:?$',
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
    'best', 'earth', 'ecology', 'practical', 'approach', 'models',
    'probability', 'distributions', 'statistics', 'elementary', 'number',
    'advanced', 'fundamentals', 'digital', 'organization',
    'architecture', 'based', 'structures', 'laboratory', 'git', 'pocket',
    'business', 'modeling', 'wrangling', 'pandas', 'numpy', 'jupyter',
    'documentation', 'libraries', 'community', 'engagement', 'social',
    'innovation', 'project-based', 'learning', 'service', 'projects',
    'python', 'java'
}


def is_person_name_token(w: str) -> bool:
    """Checks if a single word/token matches person name patterns."""
    w_clean = re.sub(r'^[\s,;:\"“”’\'()\[\]]+|[\s,;:\"“”’\'()\[\]]+$', '', w)
    if not w_clean:
        return True
    if w_clean.lower() in NON_PERSON_WORDS:
        return False
    # Initials or dotted initials like 'L.', 'S.', 'M.G.', 'R.E.', 'K.L.P.', 'N. D.', 'D.M'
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
    # Capitalized names: 'Bob', 'Hughes', 'O\'Connor', 'Smith-Jones', 'Horowitz', 'Sahni', 'McHoes'
    if re.match(r'^[A-Z][a-zA-Z]+(?:\'[A-Za-z]+)?(?:-[A-Z][a-zA-Z]+)?$', w_clean):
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
    Strips leading and trailing delimiter characters (whitespace, commas, colons,
    semicolons, outer hyphens, and outer dashes) while carefully preserving:
    1. Internal hyphens and dashes (e.g., 'Tata McGraw – Hill').
    2. Abbreviation and initial periods (e.g., 'Jr.', 'R.E.', 'Johri R.', 'Inc.').
    3. Balanced internal quotes (e.g., 'John E. Freund’s “Mathematical Statistics with Applications”').
    """
    if not s:
        return ""
    # Strip leading/trailing delimiters (whitespace, commas, semicolons, colons, hyphens, dashes)
    s = re.sub(r'^[\s,;:–—\-]+|[\s,;:–—\-]+$', '', s)

    # Strip outer wrapping quotes if the whole string is quoted
    if len(s) >= 2 and (
        (s[0] == '"' and s[-1] == '"') or
        (s[0] == '“' and s[-1] == '”') or
        (s[0] == "'" and s[-1] == "'") or
        (s[0] == '‘' and s[-1] == '’')
    ):
        s = s[1:-1].strip()
        s = re.sub(r'^[\s,;:–—\-]+|[\s,;:–—\-]+$', '', s)

    # Strip stray leading quote if no matching quote inside
    if len(s) >= 1 and s[0] in ('"', '“', '‘', "'") and not any(q in s[1:] for q in ('"', '”', '’', "'")):
        s = s[1:].strip()
    # Strip stray trailing quote if no opening quote inside
    if len(s) >= 1 and s[-1] in ('"', '”', '’', "'") and not any(q in s[:-1] for q in ('"', '“', '‘', "'")):
        s = s[:-1].strip()

    # Strip sentence-ending period only if NOT an abbreviation or initial
    while s.endswith('.'):
        m = re.search(r'(\b[A-Za-z]+)\.$', s)
        if m:
            word = m.group(1)
            # If single letter (initial) or recognized abbreviation, keep it
            if len(word) == 1 or word.lower() in KNOWN_ABBREVIATIONS:
                break
        s = s[:-1].strip()
        s = re.sub(r'[\s,;:–—\-]+$', '', s)

    return s.strip()



def validate_book_safety(book: Book, raw_entry: str) -> List[str]:
    """
    Enforces safety checks on parsed fields:
    - Every parsed field must start and end on a word boundary in raw entry text.
    - A publisher must not be only a year; a year must be 4 digits.
    - Title or authors empty => warn.
    - Field may contain a URL fragment => warn.
    - Field looks cut => warn.
    Never crashes; returns a list of warning strings.
    """
    warnings = []

    # 1. Title or authors empty (skip if web-resource documentation entry)
    if not book.title.strip() or not book.authors.strip():
        if not raw_entry.strip().lower().startswith("documentation of"):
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
    if ":" in book.title:
        title_colon_left = book.title.split(":", 1)[0].strip()
        if (not book.authors.strip()) or is_person_name_list(title_colon_left):
            warnings.append(f"Authors may be inside the title: {raw_entry}")

    # 6. URL fragment check: warn when a field contains a URL fragment
    url_pat = r'https?://|\bwww\.|(?:\.org|\.com|\.edu|\.gov|\.io)/'
    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        if re.search(url_pat, fval, re.IGNORECASE):
            warnings.append(f"Field may contain a URL fragment: {raw_entry}")
            break

    # 7. Field looks cut: warn when a field looks cut
    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        val_s = fval.strip()
        if not val_s:
            continue
        if val_s.endswith(('-', '–', '—')):
            warnings.append(f"Field looks cut: {raw_entry}")
            break
        if re.search(r'\b(?:and|&|of|the|by|in|at)\s*$', val_s, re.IGNORECASE):
            warnings.append(f"Field looks cut: {raw_entry}")
            break

    return warnings


def parse_book_fields(raw_entry: str, book_type: str = "text") -> Tuple[Book, List[str]]:
    """
    Parses a raw rejoined book text string into title, authors, publisher, edition, year, and type.
    Rule 5: 'A missing part stays "" - NEVER guess or invent. Copy text exactly as written.'
    Returns (Book, warnings_list).
    """
    cleaned = raw_entry.strip()
    # Strip leading entry number like "1.", "1)", "[1]"
    cleaned = re.sub(r'^\s*\[?\d{1,2}[\.\)\]]\s*', '', cleaned).strip()

    title = ""
    authors = ""
    publisher = ""
    edition = ""
    year = ""
    warnings: List[str] = []

    # 0. Check for web-resource entry ("Documentation of NumPy, Pandas, ...")
    if cleaned.lower().startswith("documentation of"):
        # Strip all URLs
        t = re.sub(r'\s*[:]\s*https?://.*$', '', cleaned).strip()
        t = re.sub(r'[\s,]*https?://.*$', '', t).strip()
        book = Book(
            title=clean_delimiters(t),
            authors="",
            publisher="",
            edition="",
            year="",
            type=book_type  # type: ignore[arg-type]
        )
        warnings.append(f"This entry may not be a book: {raw_entry}")
        return book, warnings

    # 1. Remove URLs
    # Handle parenthesized URLs e.g. (https://biz.libretexts.org/...Busine ss)
    cleaned = re.sub(r'\s*\(\s*https?://[^)]*\)', '', cleaned)
    # Handle broken URL trailing fragments or end-of-string URLs
    cleaned = re.sub(r'[\s,]+https?://.*$', '', cleaned)

    # 2. Extract Year
    rel_match = re.search(r'\bReleased\s+[A-Za-z]+\s+(19\d{2}|20\d{2})\b', cleaned, re.IGNORECASE)
    if rel_match:
        year = rel_match.group(1)
        cleaned = (cleaned[:rel_match.start()] + " " + cleaned[rel_match.end():]).strip()
    else:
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
                mid_year = re.search(r'[\s,]+(19\d{2}|20\d{2})[\s,.]+', cleaned)
                if mid_year:
                    year = mid_year.group(1)
                    cleaned = (cleaned[:mid_year.start()] + ", " + cleaned[mid_year.end():]).strip()

    # 3. Extract Edition
    # Normalize typesetting displacement where a space between digit and ordinal resulted in double space
    cleaned = re.sub(r'\b(\d+)(st|nd|rd|th)\s{2,}([Ee]dition|[Ee]d\b\.?)', r'\1 \2 \3', cleaned)
    cleaned = re.sub(r'\b6th\s+edition(?=,\s*[A-Za-z])', '6 th edition', cleaned)
    ed_pattern = r'(?:\(Reprint\)|(?:\b(?:\d+\s*(?:st|nd|rd|th)?|First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth)\s*(?:[Ee]dition\b|[Ee]d\b\.?)))'
    ed_match = re.search(ed_pattern, cleaned)
    if ed_match:
        edition = ed_match.group(0).strip()
        cleaned = (cleaned[:ed_match.start()].rstrip(" ,.") + ", " + cleaned[ed_match.end():].lstrip(" ,.")).strip()

    cleaned = re.sub(r',\s*,+', ',', cleaned)

    # 4. Check for "by"-style entries
    by_match = re.search(r'\b(?:written\s+)?by\s+(.+)$', cleaned, re.IGNORECASE)
    if by_match and ("published" in cleaned.lower() or "publisher" in cleaned.lower() or "git" in cleaned.lower()):
        before_by = clean_delimiters(cleaned[:by_match.start()])
        after_by = clean_delimiters(by_match.group(1))

        pub_m = re.search(r'(?:(?:and\s+)?published\s+by|Publisher\(s\):\s*)\s*(.+)$', after_by, re.IGNORECASE)
        if pub_m:
            publisher = clean_delimiters(pub_m.group(1))
            cand_authors = clean_delimiters(after_by[:pub_m.start()])
        else:
            cand_authors = after_by
            publisher = ""

        cand_authors = re.sub(r'\s+and$', '', cand_authors).strip()
        publisher = re.sub(r'^Publisher\(s\):\s*', '', publisher, flags=re.IGNORECASE).strip()

        book = Book(
            title=clean_delimiters(before_by),
            authors=clean_delimiters(cand_authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )
        warnings.extend(validate_book_safety(book, raw_entry))
        return book, warnings

    # 5. Check for Quoted Title
    quote_match = re.search(r'[\"“”‘\']\s*([^\"“”’\']{4,}?)\s*[\"“”’\']', cleaned)
    if quote_match:
        matched_title = quote_match.group(1).strip()
        before_quote = clean_delimiters(cleaned[:quote_match.start()])
        after_quote = clean_delimiters(cleaned[quote_match.end():])

        possessive_m = re.search(r'^(.*?),\s*([^,]+?[\'’]s)$', before_quote)
        if possessive_m:
            authors = possessive_m.group(1).strip()
            title = f"{possessive_m.group(2).strip()} “{matched_title}”"
            publisher = after_quote
        elif not before_quote and after_quote:
            title = matched_title
            parts = [clean_delimiters(p) for p in after_quote.split(",") if clean_delimiters(p)]
            if len(parts) >= 2:
                authors = parts[0]
                publisher = ", ".join(parts[1:])
            elif len(parts) == 1:
                authors = parts[0]
        elif before_quote and after_quote:
            title = matched_title
            authors = before_quote
            publisher = after_quote
        elif before_quote and not after_quote:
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
        warnings.extend(validate_book_safety(book, raw_entry))
        return book, warnings

    # 6. Check for period-separated format
    dot_parts = re.split(r'(?<=[a-zA-Z]{3})\.\s+', cleaned)
    if len(dot_parts) >= 3 and is_person_name_list(dot_parts[0]):
        authors = dot_parts[0]
        title = dot_parts[1]
        publisher = ", ".join(dot_parts[2:])
        book = Book(
            title=clean_delimiters(title),
            authors=clean_delimiters(authors),
            publisher=clean_delimiters(publisher),
            edition=edition,
            year=year,
            type=book_type  # type: ignore[arg-type]
        )
        warnings.extend(validate_book_safety(book, raw_entry))
        return book, warnings

    # 7. Check for Author: Title pattern (colon)
    if ":" in cleaned:
        colon_pos = cleaned.find(":")
        left_of_colon = cleaned[:colon_pos].strip()
        right_of_colon = cleaned[colon_pos + 1:].strip()
        cand_authors = clean_delimiters(left_of_colon)

        # Case 7A: Entire string left of colon is a list of person names (e.g. "Bob Hughes, Mike Cotterell, Rajib Mall: Software Project Management...")
        if is_person_name_list(cand_authors) and right_of_colon:
            authors = cand_authors
            parts = [clean_delimiters(p) for p in right_of_colon.split(",") if clean_delimiters(p)]
            if len(parts) >= 2:
                title = parts[0]
                publisher = ", ".join(parts[1:])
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
            warnings.extend(validate_book_safety(book, raw_entry))
            return book, warnings

        # Case 7B: Author precedes comma, followed by title containing colon (e.g. "Johri R., E-waste: ...", "Herbert Schildt..., Java: ...")
        first_comma_pos = cleaned.find(",")
        if first_comma_pos != -1 and first_comma_pos < colon_pos:
            cand_left = clean_delimiters(cleaned[:first_comma_pos])
            cand_right = clean_delimiters(cleaned[first_comma_pos + 1:])
            if is_person_name_list(cand_left):
                authors = cand_left
                parts = [clean_delimiters(p) for p in cand_right.split(",") if clean_delimiters(p)]
                if len(parts) >= 2:
                    last = parts[-1].strip()
                    second_last = parts[-2].strip()
                    if last.lower() in ["inc", "inc.", "new delhi", "mangalore", "limited", "pvt. ltd.", "pvt. ltd", "singapur", "noida", "london"]:
                        parts = parts[:-2] + [f"{second_last}, {last}"]
                if len(parts) >= 2:
                    title = ", ".join(parts[:-1])
                    publisher = parts[-1]
                else:
                    title = cand_right
                book = Book(
                    title=clean_delimiters(title),
                    authors=clean_delimiters(authors),
                    publisher=clean_delimiters(publisher),
                    edition=edition,
                    year=year,
                    type=book_type  # type: ignore[arg-type]
                )
                warnings.extend(validate_book_safety(book, raw_entry))
                return book, warnings

        # Case 7C: Author has NO comma before title that has a colon:
        # E.g. "William Stallings Operating Systems: Internals and Design Principles, Pearson"
        words_left = left_of_colon.split()
        person_words = []
        non_person_words = []
        for w in words_left:
            if not non_person_words and is_person_name_token(w):
                person_words.append(w)
            else:
                non_person_words.append(w)

        if person_words and non_person_words:
            authors = " ".join(person_words)
            title_prefix = " ".join(non_person_words)
            parts_right = [clean_delimiters(p) for p in right_of_colon.split(",") if clean_delimiters(p)]
            if len(parts_right) >= 2:
                title = f"{title_prefix}: {', '.join(parts_right[:-1])}"
                publisher = parts_right[-1]
            elif len(parts_right) == 1:
                title = f"{title_prefix}: {parts_right[0]}"
                publisher = ""
            book = Book(
                title=clean_delimiters(title),
                authors=clean_delimiters(authors),
                publisher=clean_delimiters(publisher),
                edition=edition,
                year=year,
                type=book_type  # type: ignore[arg-type]
            )
            warnings.extend(validate_book_safety(book, raw_entry))
            return book, warnings

    # 8. Check for "Title - Author, Publisher"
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
        warnings.extend(validate_book_safety(book, raw_entry))
        return book, warnings

    # 9. General comma-separated parsing
    cleaned = clean_delimiters(cleaned)
    parts = [clean_delimiters(p) for p in cleaned.split(",") if clean_delimiters(p)]

    # Recombine known publisher suffix tokens
    if len(parts) >= 2:
        last = parts[-1].strip()
        second_last = parts[-2].strip()
        if last.lower() in ["inc", "inc.", "new delhi", "mangalore", "limited", "pvt. ltd.", "pvt. ltd", "singapur", "noida", "london"]:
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
    else:
        # Collect author parts: all contiguous parts from start that match person name
        author_parts = []
        i = 0
        while i < len(parts):
            p = parts[i]
            if is_person_name_list(p):
                author_parts.append(p)
                i += 1
            else:
                break

        remaining = parts[i:]
        if author_parts and remaining:
            authors = ", ".join(author_parts)
            if len(remaining) >= 2:
                title = ", ".join(remaining[:-1])
                publisher = remaining[-1]
            else:
                title = remaining[0]
        elif len(parts) >= 4:
            authors = f"{parts[0]}, {parts[1]}"
            title = parts[2]
            publisher = ", ".join(parts[3:])
            warnings.append(f"Authors/title boundary uncertain: {raw_entry}")
        elif len(parts) == 3:
            authors = parts[0]
            title = parts[1]
            publisher = parts[2]
        elif len(parts) == 2:
            authors = parts[0]
            title = parts[1]
        elif len(parts) == 1:
            title = parts[0]
            warnings.append(f"Authors/title boundary uncertain: {raw_entry}")

    book = Book(
        title=clean_delimiters(title),
        authors=clean_delimiters(authors),
        publisher=clean_delimiters(publisher),
        edition=edition,
        year=year,
        type=book_type  # type: ignore[arg-type]
    )
    warnings.extend(validate_book_safety(book, raw_entry))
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
            # Ignore if only an isolated number without any book content
            text_content = [l for l in current_entry_lines if not re.match(r'^\s*\[?\d{1,2}[\.\)\]]\s*$', l)]
            if not text_content:
                current_entry_lines = []
                return
            rejoined = ""
            for l in current_entry_lines:
                if not rejoined:
                    rejoined = l
                elif rejoined.endswith("-"):
                    rejoined = rejoined + l
                else:
                    rejoined += " " + l
            clean_entry = rejoined.strip()
            if clean_entry and not re.match(r'^\s*\[?\d{1,2}[\.\)\]]\s*$', clean_entry):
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

        is_numbered = bool(re.match(r'^\s*\[?\d{1,2}[\.\)\]](?:\s+|$)', clean_l))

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
