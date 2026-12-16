import logging
from typing import List, Counter
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import CLASS_STRENGTH, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB
from app.schemas import SyllabusExtractResponse, Course, ErrorResponse
from app.services.pdf_reader import read_pdf, PDFReadError
from app.services.course_splitter import split_courses
from app.services.book_parser import extract_books_for_course
from app.services.semester import resolve_course_semester, ROMAN_TO_ARABIC

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Extraction"])


@router.post(
    "/extract",
    response_model=SyllabusExtractResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file or empty file"},
        413: {"model": ErrorResponse, "description": "File too large"},
        422: {"model": ErrorResponse, "description": "Unreadable PDF or no courses found"},
    },
    summary="Extract textbooks and reference books from VTU syllabus PDF",
)
async def extract_syllabus(file: UploadFile = File(...)):
    """
    Extracts course details, textbooks, and reference books from an uploaded VTU syllabus PDF.
    Validates file format, file size, readability, and course structure.
    """
    # 1. Validate file extension
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error_code": "INVALID_FILE_TYPE", "message": "Uploaded file is not a PDF"}
        )

    # 2. Read file content and check size & emptiness
    content = await file.read()
    if len(content) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error_code": "EMPTY_FILE", "message": "Uploaded file is empty (0 bytes)"}
        )

    if len(content) > MAX_UPLOAD_BYTES:
        return JSONResponse(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            content={
                "error_code": "FILE_TOO_LARGE",
                "message": f"File size ({len(content) / (1024*1024):.1f} MB) exceeds maximum allowed limit of {MAX_UPLOAD_MB} MB"
            }
        )

    # 3. Read PDF pages using pdfplumber (with PyMuPDF fallback)
    try:
        pages = read_pdf(content)
    except PDFReadError as e:
        status_code = status.HTTP_400_BAD_REQUEST if e.error_code in ["EMPTY_FILE", "INVALID_FILE_TYPE"] else status.HTTP_422_UNPROCESSABLE_ENTITY
        return JSONResponse(
            status_code=status_code,
            content={"error_code": e.error_code, "message": e.message}
        )
    except Exception as exc:
        logger.exception("Unexpected error while reading PDF")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error_code": "UNREADABLE_PDF", "message": f"PDF is unreadable or corrupted: {str(exc)}"}
        )

    # 4. Split PDF into courses
    courses_raw = split_courses(pages)
    if not courses_raw:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": "NO_COURSES_FOUND",
                "message": "This PDF does not look like a VTU syllabus. No course header (title, semester, course code) was found. Please upload the official VTU syllabus PDF."
            }
        )

    # 5. Extract books and build Course objects
    all_warnings: List[str] = []
    extracted_courses: List[Course] = []
    semesters_found: List[str] = []

    for c_raw in courses_raw:
        # Include any course-level warnings (e.g. course code normalization)
        if c_raw.warnings:
            all_warnings.extend(c_raw.warnings)

        # Resolve semester (course-code-first, fallback to header)
        resolved_sem, warn = resolve_course_semester(c_raw.semester, c_raw.course_code)
        if warn:
            all_warnings.append(warn)
        if resolved_sem:
            semesters_found.append(resolved_sem)

        # Extract books for course
        books, course_warnings = extract_books_for_course(c_raw)
        all_warnings.extend(course_warnings)

        extracted_courses.append(Course(
            course_code=c_raw.course_code,
            course_title=c_raw.course_title,
            semester=resolved_sem,
            books=books
        ))

    # 6. Determine syllabus-level semester
    # Mixed semesters: sorted unique list joined with ", " (e.g. "III, IV")
    overall_semester = ""
    if semesters_found:
        unique_sems = sorted(list(set(semesters_found)), key=lambda s: ROMAN_TO_ARABIC.get(s, 99))
        overall_semester = ", ".join(unique_sems)
    else:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error_code": "NO_SEMESTER_FOUND", "message": "No semester found anywhere in the syllabus"}
        )

    return SyllabusExtractResponse(
        semester=overall_semester,
        class_strength=CLASS_STRENGTH,
        courses=extracted_courses,
        warnings=all_warnings
    )
