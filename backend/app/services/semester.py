import re
from typing import Optional, Tuple

ROMAN_TO_ARABIC = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
}

ARABIC_TO_ROMAN = {v: k for k, v in ROMAN_TO_ARABIC.items()}


def normalize_semester(val: Optional[str]) -> str:
    """
    Normalizes a semester representation (e.g., '5', 'V', 'Semester 5', 'Fifth')
    to standard uppercase Roman numeral ('V'). Returns empty string if invalid.
    """
    if not val:
        return ""
    text = str(val).strip().upper()

    # Direct match for Roman numeral
    if text in ROMAN_TO_ARABIC:
        return text

    # Direct match for single digit 1-8
    if text.isdigit():
        num = int(text)
        return ARABIC_TO_ROMAN.get(num, "")

    # Check for digit inside strings like "5th", "Semester 5", "Sem 5"
    m_digit = re.search(r'\b([1-8])(?:st|nd|rd|th)?\b', text)
    if m_digit:
        return ARABIC_TO_ROMAN.get(int(m_digit.group(1)), "")

    # Check for Roman numeral inside string like "Semester V", "Sem-V"
    m_roman = re.search(r'\b(VIII|VII|VI|IV|V|III|II|I)\b', text)
    if m_roman:
        return m_roman.group(1)

    return ""


def extract_semester_digit_from_code(course_code: str) -> Optional[int]:
    """
    Extracts the semester digit from a VTU course code.
    E.g. BCS501 -> 5, BCSL504 -> 5, BCS515A -> 5, 21CS51 -> 5,
    1BMATCS301 -> 3, 1BCS302 -> 3, 1BCSL307A -> 3, 1BCP308 -> 3.
    The semester digit is the first digit of its 3-digit number (following the department letters),
    NOT any leading scheme/stream digit like '1'.
    """
    if not course_code:
        return None

    code = course_code.strip().upper()
    # 1st-year cycle codes (e.g. BCHES102/202, BMATS101, BMATS201, BPHYS102/202, BPOPS103/203)
    m_first_year = re.match(r'^[A-Z]{4,6}([12])\d{2}', code)
    if m_first_year:
        return int(m_first_year.group(1))

    # In all VTU schemes, the semester digit is the first digit following the department/subject letters
    m = re.search(r'[A-Z]+(\d)', code)
    if m:
        digit = int(m.group(1))
        if 1 <= digit <= 8:
            return digit

    # Fallback: first valid digit in string
    digits = [int(c) for c in code if c.isdigit() and 1 <= int(c) <= 8]
    return digits[0] if digits else None


def cross_check_semester(course_sem: str, course_code: str) -> Optional[str]:
    """
    Cross-checks the semester extracted from the header with the digit in the course code.
    Returns a warning message on mismatch, or None if consistent.
    """
    norm_sem = normalize_semester(course_sem)
    if not norm_sem:
        return f"Could not determine valid semester for course '{course_code}' from header '{course_sem}'"

    sem_num = ROMAN_TO_ARABIC.get(norm_sem)
    code_digit = extract_semester_digit_from_code(course_code)

    if code_digit is not None and sem_num is not None and code_digit != sem_num:
        code_roman = ARABIC_TO_ROMAN.get(code_digit, str(code_digit))
        return (
            f"Semester mismatch for course '{course_code}': "
            f"header indicates semester '{norm_sem}' (Sem {sem_num}), "
            f"but course code indicates digit {code_digit} (Sem {code_roman}). "
            f"Using semester '{code_roman}' from course code."
        )

    return None


def resolve_course_semester(header_semester: Optional[str], course_code: str) -> Tuple[str, Optional[str]]:
    """
    Resolves a course's semester using the course code digit (1-8) first,
    falling back to the normalized header semester only when the course code yields None.
    - If header_semester is present and disagrees with the course code semester,
      emits a mismatch warning noting that the course-code semester was used.
    - If header_semester is missing/empty and the course code yields 1-8, resolves
      silently with no warning.
    - Returns ("", None) only if neither course code nor header yields a valid semester.
    """
    code_digit = extract_semester_digit_from_code(course_code)
    if code_digit is not None:
        resolved = ARABIC_TO_ROMAN[code_digit]
        if header_semester and header_semester.strip():
            warn = cross_check_semester(header_semester, course_code)
            return resolved, warn
        return resolved, None

    norm_header = normalize_semester(header_semester)
    return norm_header, None
