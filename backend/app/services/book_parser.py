import re
from typing import List, Tuple, Dict, Any, Optional

from app.config import KNOWN_PUBLISHERS
from app.schemas import Book
from app.services.course_splitter import CourseRawData

# Headings that designate textbooks
TEXTBOOK_HEADINGS = [
    r'^text\s*books?[\'’s]*\s*(?:/\s*manuals?)?\s*:?$',
    r'^text\s*book[\'’s]*\s*(?:/\s*manuals?)?\s*:?$',
    r'^books(?:\s+\([^)]*(?:title|author|publisher|edition|year)[^)]*\))?\s*:?$',  # Per Rule 3: '"Books" => type text'; skip spaced column header descriptors (avoid spaceless PDFs)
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
    r'^\d{1,2}-\d{1,2}-\d{4}\s*$', # page header dates like "16-2-2023"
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
    'python', 'java', 'cloud', 'computing', 'mastering', 'education',
    'publications', 'publishing', 'press', 'devops', 'microservices',
    'biology', 'engineers', 'testing', 'react', 'official', 'compilers',
    'modern', 'generative', 'ai', 'bioremediation', 'biomedical',
    'instrumentation', 'biomimetics', 'bio-inspired', 'electronic',
    'noses', 'tongues', 'food', 'vector', 'vectors', 'nosql',
    'android', 'blockchain', 'parallel', 'openmp', 'mpi', 'chatgpt',
    'openai', 'llms', 'llm', 'ux', 'ui', 'mcgrawhill', 'mcgraw-hill',
    'pearson', 'wiley', 'elsevier', 'springer', 'cengage', 'oreilly',
    'apress', 'packt', 'narosa', 'khanna', 'thomson',
    'core', 'volume', 'techniques', 'tools', 'outlines', 'revised',
    'physics', 'chemistry', 'optics', 'lasers', 'laser', 'quantum',
    'superconductivity', 'solid', 'state', 'course', 'new', 'age',
    'international', 'private', 'limited', 'ltd', 'company', 'stores',
    'sons', 'university', 'universities', 'indian', 'reprint',
    'for', 'of', 'the', 'with', 'from', 'to', 'in', 'on', 'by', 'into', 'non'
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
    # Capitalized names: 'Bob', 'Hughes', 'O\'Connor', 'Smith-Jones', 'Horowitz', 'Sahni', 'McHoes', 'JeffreyD.Ullman'
    if re.match(r'^[A-Z][a-zA-Z]+(?:\.[A-Z][a-zA-Z]+)?(?:\'[A-Za-z]+)?(?:-[A-Z][a-zA-Z]+)?$', w_clean):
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



def strip_footer_stamps(text: str) -> str:
    """Strips PDF page-footer stamps like '@#@11012025' and trailing date stamps."""
    if not text:
        return ""
    s = re.sub(r'@#@\d+', '', text)
    s = re.sub(r'\s+\b\d{8}\b\s*$', '', s)
    return s.strip()


def is_link_only_entry(text: str) -> bool:
    """Returns True if an entry consists only of bullets, URLs, numbers, and footer stamps."""
    s = strip_footer_stamps(text)
    if not re.search(r'(?:https?://|\bwww\.)', s, re.IGNORECASE):
        return False
    without_urls = re.sub(r'https?://\S+|\bwww\.\S+', '', s, flags=re.IGNORECASE)
    remainder = re.sub(r'[\s●•▪\-\*\.,;:/\\|()\[\]\d]+', '', without_urls)
    return not re.search(r'[A-Za-z]{2,}', remainder)


def is_non_book_resource(text: str, authors: str = "", publisher: str = "", edition: str = "", year: str = "") -> bool:
    """Detects non-book web/LMS/course resources (kept as entries with a single warning)."""
    if text.strip().lower().startswith("documentation of"):
        return True
    if edition or year or publisher:
        return False
    if authors and is_person_name_list(authors):
        return False
    return bool(
        re.search(
            r'\b(?:LMS|Courses?|Resources?|Documentation|Portal|Tutorials?)\b|\[for\s+practical\s+component\]',
            text,
            re.IGNORECASE,
        )
    )


def split_title_by_known_publisher(text: str) -> Tuple[str, str]:
    """
    When title and publisher have no separating comma, look for a known publisher
    from config.KNOWN_PUBLISHERS and split there. Returns (title, publisher).
    """
    if not text:
        return "", ""
    pubs = sorted(KNOWN_PUBLISHERS, key=len, reverse=True)
    pub_alt = "|".join(re.escape(p) for p in pubs)
    pattern = re.compile(
        rf'^(?P<title>.+?)\s+(?P<pub>(?:{pub_alt})(?:\s+(?:Education|India|Press|Publications?|Publishing|Media|Ltd\.?|Inc\.?|Pvt\.?\s*Ltd\.?))*)\s*$',
        re.IGNORECASE,
    )
    m = pattern.match(text.strip())
    if m:
        t = clean_delimiters(m.group("title"))
        p = clean_delimiters(m.group("pub"))
        if t and p:
            return t, p
    return text, ""


def _is_publisher_segment(text: str) -> bool:
    """Checks known publishers plus spaced 'Mc Graw...' variants and 'Taylor & Francis'."""
    if not text:
        return False
    norm = re.sub(r'\bmc\s+graw', 'McGraw', text.strip(), flags=re.IGNORECASE)
    return is_known_publisher_name(norm) or bool(
        re.match(r'^taylor\s*(?:&|and)\s*francis\b', norm, re.IGNORECASE)
    )


def _is_author_segment(text: str) -> bool:
    """Checks person name lists and '<Name> with <Name>' co-author segments."""
    if _is_publisher_segment(text):
        return False
    if is_person_name_list(text):
        return True
    cleaned = clean_delimiters(text)
    if re.search(r'\s+with\s+', cleaned, re.IGNORECASE):
        sides = re.split(r'\s+with\s+', cleaned, maxsplit=1, flags=re.IGNORECASE)
        return all(is_person_name_list(s) and len(s.split()) >= 2 for s in sides)
    return False


def _split_title_and_publishers(remaining: List[str]) -> Tuple[str, str]:
    """Peels all trailing known publisher segments from remaining parts while keeping >=1 title part."""
    if len(remaining) < 2:
        return remaining[0] if remaining else "", ""
    pub_start = len(remaining) - 1
    while pub_start > 1 and _is_publisher_segment(remaining[pub_start - 1]):
        pub_start -= 1
    return ", ".join(remaining[:pub_start]), ", ".join(remaining[pub_start:])


def is_known_publisher_name(text: str) -> bool:
    """Returns True if text starts with or is a known publisher name."""
    if not text:
        return False
    pubs = sorted(KNOWN_PUBLISHERS, key=len, reverse=True)
    pub_alt = "|".join(re.escape(p) for p in pubs)
    return bool(re.match(rf'^(?:{pub_alt})\b', text.strip(), re.IGNORECASE))


def validate_book_reasons(book: Book, raw_entry: str) -> List[Tuple[str, str]]:
    """
    Enforces safety checks on parsed fields and returns (reason_code, plain_reason) pairs.
    Never crashes.
    """
    reasons: List[Tuple[str, str]] = []

    if not book.title.strip() or not book.authors.strip():
        if not is_non_book_resource(raw_entry, book.authors, book.publisher, book.edition, book.year):
            if not (book.title.strip() and is_known_publisher_name(book.publisher)):
                reasons.append(("EMPTY_TITLE_OR_AUTHORS", "missing title or authors"))

    if book.publisher.strip() and re.match(r'^\d{4}$', book.publisher.strip()):
        reasons.append(("PUBLISHER_IS_YEAR", "could not find the publisher"))

    if book.year.strip() and not re.match(r'^\d{4}$', book.year.strip()):
        reasons.append(("INVALID_YEAR", "the publication year looks incomplete"))

    norm_raw = re.sub(r'[\"“”’\']', '"', raw_entry)
    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        if not fval or len(fval.strip()) < 2:
            continue
        norm_val = re.sub(r'[\"“”’\']', '"', fval.strip())
        pos = norm_raw.find(norm_val)
        if pos != -1:
            if pos > 0 and norm_raw[pos - 1].isalnum():
                reasons.append(("WORD_BOUNDARY", "a field may be split mid-word"))
                break
            end_pos = pos + len(norm_val)
            if end_pos < len(norm_raw) and norm_raw[end_pos].isalnum():
                reasons.append(("WORD_BOUNDARY", "a field may be split mid-word"))
                break

    if ":" in book.title:
        title_colon_left = book.title.split(":", 1)[0].strip()
        if not book.authors.strip() or is_person_name_list(title_colon_left):
            reasons.append(("AUTHORS_IN_TITLE", "could not tell where the authors end and the title starts"))

    url_pat = r'https?://|\bwww\.|(?:\.org|\.com|\.edu|\.gov|\.io)/'
    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        if re.search(url_pat, fval, re.IGNORECASE):
            reasons.append(("URL_FRAGMENT", "a web link fragment was left in the text"))
            break

    for fname, fval in [("title", book.title), ("authors", book.authors), ("publisher", book.publisher)]:
        val_s = fval.strip()
        if not val_s:
            continue
        if val_s.endswith(('-', '–', '—')) or re.search(r'\b(?:and|&|of|the|by|in|at)\s*$', val_s, re.IGNORECASE):
            reasons.append(("FIELD_LOOKS_CUT", "the title looks cut off"))
            break

    return reasons


def validate_book_safety(book: Book, raw_entry: str) -> List[str]:
    """Plain-wording safety warnings wrapper (no 'mis-parsed' or 'boundary' jargon)."""
    return [msg for _, msg in validate_book_reasons(book, raw_entry)]


def _finalize_book_and_reasons(
    title: str,
    authors: str,
    publisher: str,
    edition: str,
    year: str,
    book_type: str,
    raw_entry: str,
    extra_reasons: Optional[List[Tuple[str, str]]] = None,
) -> Tuple[Book, List[Tuple[str, str]]]:
    t_clean = clean_delimiters(title)
    # Strip stray leading closing quote or unmatched outer quotes
    t_clean = re.sub(r'^[”’\s]+', '', t_clean).strip()
    if t_clean.count('“') != t_clean.count('”'):
        t_clean = t_clean.strip('“” ').strip()
    if t_clean.count('‘') != t_clean.count('’'):
        t_clean = t_clean.strip('‘’ ').strip()
    if t_clean.count('"') % 2 == 1:
        t_clean = t_clean.strip('" ').strip()
    a_clean = clean_delimiters(authors)
    p_clean = clean_delimiters(publisher)
    ed_clean = edition

    # Move leading "et al:" / "et al." or "and <PersonName>." fragments back from Title to Authors
    et_al_m = re.match(r'^(et\s+al\.?)\s*[:.,]\s*(.+)$', t_clean, re.IGNORECASE)
    if et_al_m:
        if a_clean:
            a_clean = f"{a_clean}, {et_al_m.group(1)}"
        else:
            a_clean = et_al_m.group(1)
        t_clean = clean_delimiters(et_al_m.group(2))

    and_author_m = re.match(r'^(and\s+[A-Z][^.:,;]{1,40}?)\s*[.:]\s*(.+)$', t_clean)
    if and_author_m and is_person_name_list(and_author_m.group(1)):
        if a_clean:
            a_clean = f"{a_clean} {and_author_m.group(1)}"
        else:
            a_clean = and_author_m.group(1)
        t_clean = clean_delimiters(and_author_m.group(2))

    # Extract "Revised" / "<N>th Revised Edition" from Publisher into Edition
    rev_pub_m = re.search(
        r'\b((?:\d+\s*(?:st|nd|rd|th)\s+)?Revised(?:\s+(?:Edition|Ed\.?))?)\b',
        p_clean,
        re.IGNORECASE,
    )
    if rev_pub_m:
        rev_text = rev_pub_m.group(1).strip()
        p_clean = clean_delimiters(
            (p_clean[:rev_pub_m.start()].rstrip(" ,.") + ", " + p_clean[rev_pub_m.end():].lstrip(" ,.")).strip()
        )
        p_clean = re.sub(r'^,\s*|,\s*$', '', p_clean).strip()
        if not ed_clean:
            ed_clean = rev_text
        elif "revised" not in ed_clean.lower():
            ed_clean = f"{ed_clean} ({rev_text})" if rev_text.lower() == "revised" else rev_text

    if not p_clean and t_clean:
        t_split, p_split = split_title_by_known_publisher(t_clean)
        if p_split:
            t_clean = t_split
            p_clean = p_split

    book = Book(
        title=t_clean,
        authors=a_clean,
        publisher=p_clean,
        edition=ed_clean,
        year=year,
        type=book_type,  # type: ignore[arg-type]
    )

    if is_non_book_resource(raw_entry, a_clean, p_clean, ed_clean, year):
        return book, [("MAY_NOT_BE_A_BOOK", "this may not be a book")]

    combined: List[Tuple[str, str]] = []
    seen_codes = set()
    for code, msg in (extra_reasons or []) + validate_book_reasons(book, raw_entry):
        if code not in seen_codes:
            seen_codes.add(code)
            combined.append((code, msg))
    return book, combined


def parse_book_with_reasons(raw_entry: str, book_type: str = "text") -> Tuple[Book, List[Tuple[str, str]]]:
    """
    Parses a raw rejoined book text string into title, authors, publisher, edition, year, and type.
    Rule 5: 'A missing part stays "" - NEVER guess or invent. Copy text exactly as written.'
    Returns (Book, [(reason_code, plain_reason), ...]).
    """
    cleaned = strip_footer_stamps(raw_entry)
    # Strip leading TEXT BOOK / TEXTBOOK / REFERENCE BOOK prefixes before entry numbers
    cleaned = re.sub(
        r'^\s*(?:TEXT\s*BOOKS?|REFERENCE\s*BOOKS?)\s*[:\-]?\s*',
        '',
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    # Strip leading entry number or bullet like "1.", "1)", "[1]", "●"
    cleaned = re.sub(r'^\s*(?:\[?\d{1,2}[\.\)\]]|[●•▪])\s*', '', cleaned).strip()

    title = ""
    authors = ""
    publisher = ""
    edition = ""
    year = ""
    extra_reasons: List[Tuple[str, str]] = []

    # 0. Check for web-resource entry ("Documentation of NumPy, Pandas, ...")
    if cleaned.lower().startswith("documentation of"):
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
        return book, [("MAY_NOT_BE_A_BOOK", "this may not be a book")]

    # 1. Remove URLs while keeping real words
    cleaned = re.sub(r'\s*\(\s*https?://[^)]*\)', '', cleaned)
    cleaned = re.sub(r'[\s,]+https?://.*$', '', cleaned)
    cleaned = re.sub(r'(?:Available\s+at\s*:?\s*)?https?://\S+', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\bwww\.\S+', '', cleaned, flags=re.IGNORECASE).strip()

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
            end_year = re.search(r'[\s,]+(19\d{2}|20\d{2})(?:\s+(?:[Ee]dition|[Ee]d\.?))?\.?\s*$', cleaned)
            if end_year:
                year = end_year.group(1)
                cleaned = cleaned[:end_year.start()].rstrip(" ,.") + "."
            else:
                mid_year = re.search(r'[\s,]+(19\d{2}|20\d{2})(?:\s+(?:[Ee]dition|[Ee]d\.?))?[\s,.]+', cleaned)
                if mid_year:
                    year = mid_year.group(1)
                    cleaned = (cleaned[:mid_year.start()] + ", " + cleaned[mid_year.end():]).strip()

    # 3. Extract Edition
    # Normalize typesetting displacement where a space between digit and ordinal resulted in double space
    cleaned = re.sub(r'\b(\d+)(st|nd|rd|th)\s{2,}([Ee]dition|[Ee]d\b\.?)', r'\1 \2 \3', cleaned)
    cleaned = re.sub(r'\b6th\s+edition(?=,\s*[A-Za-z])', '6 th edition', cleaned)
    ed_pattern = (
        r'(?:\(Reprint\)'
        r'|\b(?:II|III|IV|V|VI|VII|VIII|IX|X)\s+(?i:edition\b|ed\b\.?)'
        r'|(?i:\b(?:Indian|International|Global|Special|Student)\s+(?:edition\b|ed\b\.?))'
        r'|(?i:\b(?:\d+\s*(?:st|nd|rd|th)?(?:\s+revised)?|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|revised)\s*(?:edition\b|ed\b\.?)(?:\s*\((?:indian|international|global|revised|low\s+price|special|student)(?:\s+(?:edition|ed\.?))?\))?))'
    )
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

        return _finalize_book_and_reasons(
            before_by, cand_authors, publisher, edition, year, book_type, raw_entry
        )

    # 4B. Check for Title-first ", by <Authors>, <Publisher>" (e.g. "..., By Anany Levitin, Pearson")
    comma_by_match = re.search(r',\s+by\s+([A-Z].+)$', cleaned, re.IGNORECASE)
    if comma_by_match:
        cand_title = clean_delimiters(cleaned[:comma_by_match.start()])
        after_by_parts = [clean_delimiters(p) for p in comma_by_match.group(1).split(",") if clean_delimiters(p)]
        a_parts = []
        idx = 0
        while idx < len(after_by_parts) and not is_known_publisher_name(after_by_parts[idx]) and is_person_name_list(after_by_parts[idx]):
            a_parts.append(after_by_parts[idx])
            idx += 1
        if cand_title and a_parts:
            return _finalize_book_and_reasons(
                cand_title,
                ", ".join(a_parts),
                ", ".join(after_by_parts[idx:]),
                edition,
                year,
                book_type,
                raw_entry,
            )

    # 4C. General "<Title> by <Authors>, <Publisher>" (without requiring "published"/"publisher" keywords)
    plain_by_match = re.search(r'^(.+?)\s+by\s+([A-Z].+)$', cleaned)
    if plain_by_match:
        cand_title = clean_delimiters(plain_by_match.group(1))
        after_parts = [clean_delimiters(p) for p in plain_by_match.group(2).split(",") if clean_delimiters(p)]
        if cand_title and not is_person_name_list(cand_title) and after_parts:
            a_parts_4c = []
            idx_4c = 0
            while (
                idx_4c < len(after_parts)
                and not _is_publisher_segment(after_parts[idx_4c])
                and not split_title_by_known_publisher(after_parts[idx_4c])[1]
                and _is_author_segment(after_parts[idx_4c])
            ):
                a_parts_4c.append(after_parts[idx_4c])
                idx_4c += 1
            if a_parts_4c:
                return _finalize_book_and_reasons(
                    cand_title,
                    ", ".join(a_parts_4c),
                    ", ".join(after_parts[idx_4c:]),
                    edition,
                    year,
                    book_type,
                    raw_entry,
                )

    # 5. Check for Quoted Title (match double quotes properly so internal apostrophes don't break)
    quote_match = (
        re.search(r'“([^”]{4,}?)”', cleaned)
        or re.search(r'"([^"]{4,}?)"', cleaned)
        or re.search(r'‘([^’]{4,}?)’', cleaned)
    )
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
            if (
                not is_person_name_list(before_quote)
                and is_person_name_list(matched_title)
                and len(matched_title.split()) >= 2
            ):
                title = before_quote
                authors = matched_title
                publisher = after_quote
                extra_reasons.append(("QUOTED_AUTHOR_SWAP", "swapped quoted author and title"))
            else:
                title = matched_title
                authors = before_quote
                publisher = after_quote
        elif before_quote and not after_quote:
            title = matched_title
            authors = before_quote
        else:
            title = matched_title

        return _finalize_book_and_reasons(
            title, authors, publisher, edition, year, book_type, raw_entry, extra_reasons=extra_reasons
        )

    # Strip unclosed opening quote if present
    if cleaned.startswith(('“', '"')) and cleaned.count('”') == 0 and cleaned.count('"') <= 1:
        cleaned = cleaned[1:].strip()

    # 6. Check for period-separated format
    dot_parts = re.split(r'(?<=[a-zA-Z]{3})\.\s+', cleaned)
    if len(dot_parts) >= 3 and is_person_name_list(dot_parts[0]):
        authors = dot_parts[0]
        title = dot_parts[1]
        publisher = ", ".join(dot_parts[2:])
        return _finalize_book_and_reasons(
            title, authors, publisher, edition, year, book_type, raw_entry
        )

    # 7. Check for Author: Title pattern (colon) — let Branch 8 handle "<Authors> – <Title: Subtitle>"
    has_dash_authors_before_colon = ":" in cleaned and any(
        sep in cleaned[:cleaned.find(":")]
        and is_person_name_list(clean_delimiters(cleaned[:cleaned.find(":")].split(sep, 1)[0]))
        for sep in (" – ", " — ", " - ")
    )
    if ":" in cleaned and not has_dash_authors_before_colon:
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
            return _finalize_book_and_reasons(
                title, authors, publisher, edition, year, book_type, raw_entry
            )

        # Case 7B: Author(s) precede comma(s), followed by title containing colon
        first_comma_pos = cleaned.find(",")
        if first_comma_pos != -1 and first_comma_pos < colon_pos:
            left_parts = [clean_delimiters(p) for p in cleaned[:colon_pos].split(",") if clean_delimiters(p)]
            a_parts_7b = []
            idx_7b = 0
            while idx_7b < len(left_parts) - 1 and is_person_name_list(left_parts[idx_7b]):
                a_parts_7b.append(left_parts[idx_7b])
                idx_7b += 1
            if a_parts_7b:
                authors = ", ".join(a_parts_7b)
                title_start_in_cleaned = cleaned.find(left_parts[idx_7b])
                cand_right = clean_delimiters(cleaned[title_start_in_cleaned:])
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
                return _finalize_book_and_reasons(
                    title, authors, publisher, edition, year, book_type, raw_entry
                )

        # Case 7C: Author has NO comma before title that has a colon:
        # E.g. "William Stallings Operating Systems: Internals and Design Principles, Pearson"
        # Do not split if right_of_colon already has a person-name list after comma (e.g. "Compilers: Principles, Techniques, and Tools, A. Aho...")
        right_parts_check = [clean_delimiters(p) for p in right_of_colon.split(",") if clean_delimiters(p)]
        has_author_after_colon = any(is_person_name_list(p) for p in right_parts_check)
        words_left = left_of_colon.split()
        person_words = []
        non_person_words = []
        for w in words_left:
            if not non_person_words and is_person_name_token(w):
                person_words.append(w)
            else:
                non_person_words.append(w)

        if person_words and non_person_words and not has_author_after_colon:
            authors = " ".join(person_words)
            title_prefix = " ".join(non_person_words)
            parts_right = [clean_delimiters(p) for p in right_of_colon.split(",") if clean_delimiters(p)]
            if len(parts_right) >= 2:
                title = f"{title_prefix}: {', '.join(parts_right[:-1])}"
                publisher = parts_right[-1]
            elif len(parts_right) == 1:
                title = f"{title_prefix}: {parts_right[0]}"
                publisher = ""
            return _finalize_book_and_reasons(
                title, authors, publisher, edition, year, book_type, raw_entry
            )

    # 8. Check for "Authors – Title, Publisher" or "Title - Author, Publisher"
    dash_sep = next((sep for sep in (" – ", " — ", " - ") if sep in cleaned), None)
    if not dash_sep and "- " in cleaned:
        cand_left, cand_right = cleaned.split("- ", 1)
        cr_parts = [clean_delimiters(p) for p in clean_delimiters(cand_right).split(",") if clean_delimiters(p)]
        if (
            not is_person_name_list(clean_delimiters(cand_left))
            and cr_parts
            and len(cr_parts[0].split()) >= 2
            and _is_author_segment(cr_parts[0])
        ):
            dash_sep = "- "
    if dash_sep:
        dash_parts = cleaned.split(dash_sep, 1)
        left_side = clean_delimiters(dash_parts[0])
        right_side = clean_delimiters(dash_parts[1])
        right_parts = [clean_delimiters(p) for p in right_side.split(",") if clean_delimiters(p)]

        if is_person_name_list(left_side):
            authors = left_side
            if len(right_parts) >= 2:
                title = ", ".join(right_parts[:-1])
                publisher = right_parts[-1]
            else:
                title = right_side
            return _finalize_book_and_reasons(
                title, authors, publisher, edition, year, book_type, raw_entry
            )
        elif right_parts and is_person_name_list(right_parts[0]):
            title = left_side
            if len(right_parts) >= 2:
                authors = right_parts[0]
                publisher = ", ".join(right_parts[1:])
            else:
                authors = right_parts[0]
            return _finalize_book_and_reasons(
                title, authors, publisher, edition, year, book_type, raw_entry
            )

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
            if not split_title_by_known_publisher(p)[1] and not _is_publisher_segment(p) and _is_author_segment(p):
                author_parts.append(p)
                i += 1
            else:
                break

        remaining = parts[i:]
        if author_parts and remaining:
            authors = ", ".join(author_parts)
            title, publisher = _split_title_and_publishers(remaining)
        elif author_parts and not remaining:
            authors = ", ".join(author_parts)
            extra_reasons.append(("AUTHORS_TITLE_UNCERTAIN", "could not tell where the authors end and the title starts"))
        elif not author_parts and len(parts) >= 2:
            # Title-first (title may contain commas): Title..., Author1, Author2, Publisher
            k = 1
            while k < len(parts) and (
                _is_publisher_segment(parts[k])
                or bool(split_title_by_known_publisher(parts[k])[1])
                or not _is_author_segment(parts[k])
            ):
                k += 1
            if k < len(parts):
                title = ", ".join(parts[:k])
                a_idx = k
                t_authors = []
                while (
                    a_idx < len(parts)
                    and not split_title_by_known_publisher(parts[a_idx])[1]
                    and not _is_publisher_segment(parts[a_idx])
                    and _is_author_segment(parts[a_idx])
                ):
                    t_authors.append(parts[a_idx])
                    a_idx += 1
                authors = ", ".join(t_authors)
                publisher = ", ".join(parts[a_idx:])
            elif len(parts) == 2 and _is_publisher_segment(parts[1]):
                # Title + Known Publisher with no author
                authors = ""
                title = parts[0]
                publisher = parts[1]
            elif len(parts) >= 4:
                authors = f"{parts[0]}, {parts[1]}"
                title = parts[2]
                publisher = ", ".join(parts[3:])
                extra_reasons.append(("AUTHORS_TITLE_UNCERTAIN", "could not tell where the authors end and the title starts"))
            elif len(parts) == 3:
                authors = parts[0]
                title = parts[1]
                publisher = parts[2]
            elif len(parts) == 2:
                authors = parts[0]
                title = parts[1]
        elif len(parts) == 1:
            title = parts[0]
            extra_reasons.append(("AUTHORS_TITLE_UNCERTAIN", "could not tell where the authors end and the title starts"))

    return _finalize_book_and_reasons(
        title, authors, publisher, edition, year, book_type, raw_entry, extra_reasons=extra_reasons
    )


def parse_book_fields(raw_entry: str, book_type: str = "text") -> Tuple[Book, List[str]]:
    """Backwards-compatible wrapper returning (Book, plain_warnings_list)."""
    book, reasons = parse_book_with_reasons(raw_entry, book_type=book_type)
    if not reasons:
        return book, []
    joined = "; ".join(dict.fromkeys(msg for _, msg in reasons))
    short_raw = raw_entry if len(raw_entry) <= 160 else raw_entry[:157] + "..."
    return book, [f"{joined}. Syllabus text: {short_raw}"]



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

    def strip_heading_prefix(s: str) -> str:
        return re.sub(
            r'^\s*(?:\(?\d{1,2}\)?[\.\)\]]|\[?\d{1,2}\]|[ivxlcdm]+[\.\)]|[●•▪\-\*])\s*',
            '',
            s.strip(),
            flags=re.IGNORECASE,
        ).strip()

    # 2. Locate "Suggested Learning Resources" (fallback: standalone Textbooks / Reference headings)
    res_start_idx = -1
    for i, line in enumerate(all_lines):
        if "suggested learning resources" in line.lower():
            res_start_idx = i
            break

    if res_start_idx != -1:
        resource_lines = all_lines[res_start_idx + 1:]
    else:
        fallback_idx = -1
        for i, line in enumerate(all_lines):
            h_cand = strip_heading_prefix(line.lower())
            if any(re.match(pat, h_cand) for pat in TEXTBOOK_HEADINGS + REFERENCE_HEADINGS):
                fallback_idx = i
                break
        if fallback_idx == -1:
            warnings.append(f"Course {course.course_code}: No 'Suggested Learning Resources' section found.")
            return [], warnings
        resource_lines = all_lines[fallback_idx:]

    # 3. Truncate at termination sections (Web links, Activity Based Learning, etc.)

    valid_res_lines = []
    for line in resource_lines:
        clean_line = strip_footer_stamps(line)
        if not clean_line:
            continue
        heading_cand = strip_heading_prefix(clean_line).lower()
        if any(re.search(pat, heading_cand) for pat in TERMINATION_SECTIONS):
            break
        valid_res_lines.append(clean_line)

    if not valid_res_lines:
        warnings.append(f"{course.course_code}: 'Suggested Learning Resources' section is empty.")
        return [], warnings

    # 4. Parse section headings and group book entries
    current_type = "text"
    raw_entries: List[Tuple[str, str]] = []
    current_entry_lines: List[str] = []

    def commit_current_entry():
        nonlocal current_entry_lines
        if current_entry_lines:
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
            clean_entry = strip_footer_stamps(rejoined)
            if clean_entry and not re.match(r'^\s*\[?\d{1,2}[\.\)\]]\s*$', clean_entry):
                if not is_link_only_entry(clean_entry):
                    raw_entries.append((clean_entry, current_type))
            current_entry_lines = []

    for line in valid_res_lines:
        clean_l = line.strip()
        lower_l = clean_l.lower()
        heading_l = strip_heading_prefix(lower_l)

        # Handle split heading where 'Reference :' was followed by 'Book' or 'Books' on the next line
        if heading_l in ["book", "books"] and current_type == "reference":
            continue

        # Handle inline heading prefix like "TEXT BOOK 1. Prasanna..." or "REFERENCE BOOKS 1. ..."
        inline_text_m = re.match(r'^(?:text\s*books?)\s+(\[?\d{1,2}[\.\)\]].+)$', clean_l, re.IGNORECASE)
        inline_ref_m = re.match(r'^(?:reference\s*books?|references?)\s+(\[?\d{1,2}[\.\)\]].+)$', clean_l, re.IGNORECASE)
        if inline_text_m:
            commit_current_entry()
            current_type = "text"
            clean_l = inline_text_m.group(1).strip()
        elif inline_ref_m:
            commit_current_entry()
            current_type = "reference"
            clean_l = inline_ref_m.group(1).strip()
        else:
            is_text_heading = any(re.match(pat, heading_l) for pat in TEXTBOOK_HEADINGS)
            is_ref_heading = any(re.match(pat, heading_l) for pat in REFERENCE_HEADINGS)

            if is_text_heading:
                commit_current_entry()
                current_type = "text"
                continue
            elif is_ref_heading:
                commit_current_entry()
                current_type = "reference"
                continue

        is_numbered = bool(re.match(r'^\s*(?:\[?\d{1,2}[\.\)\]]|[●•▪])(?:\s+|$)', clean_l))

        if is_numbered:
            commit_current_entry()
            current_entry_lines.append(clean_l)
        else:
            current_entry_lines.append(clean_l)

    commit_current_entry()

    if not raw_entries:
        warnings.append(f"{course.course_code}: no books found in Suggested Learning Resources.")
        return [], warnings

    books = []
    type_counts = {"text": 0, "reference": 0}
    for raw_text, b_type in raw_entries:
        type_counts[b_type] = type_counts.get(b_type, 0) + 1
        entry_num = type_counts[b_type]
        book, reasons = parse_book_with_reasons(raw_text, book_type=b_type)
        books.append(book)
        if reasons:
            joined = "; ".join(dict.fromkeys(msg for _, msg in reasons))
            short_raw = raw_text if len(raw_text) <= 160 else raw_text[:157] + "..."
            type_label = "text" if b_type == "text" else "reference"
            warnings.append(
                f"{course.course_code}, {type_label} book {entry_num}: {joined}. Syllabus text: {short_raw}"
            )

    return books, warnings
