import logging
import uuid
from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import (
    CLASS_STRENGTH,
    MAX_UPLOAD_BYTES,
    MAX_UPLOAD_MB,
    STORAGE_DIR,
    DEPARTMENT_NAME,
    WATERMARK_ENABLED_DEFAULT,
)
from app.db.session import get_db, init_db
from app.db.models import SyllabusModel, CourseModel, BookModel, ExportModel
from app.schemas import ProcessResponse, DownloadLinks, ErrorResponse, Course
from app.services.pdf_reader import read_pdf, PDFReadError
from app.services.course_splitter import split_courses
from app.services.book_parser import extract_books_for_course
from app.services.semester import resolve_course_semester, ROMAN_TO_ARABIC
from app.services.template_engine import IndentTemplate, prepare_indent_rows
from app.services.excel_generator import generate_books_indent_xlsx
from app.services.pdf_generator import generate_pdf_with_layout

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Processing"])


@router.post(
    "/process",
    response_model=ProcessResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file or empty file"},
        413: {"model": ErrorResponse, "description": "File too large"},
        422: {"model": ErrorResponse, "description": "Unreadable PDF, scanned PDF, or no courses found"},
    },
    summary="Process VTU syllabus PDF: extract, store, and generate Excel + PDF books indent",
)
async def process_syllabus(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Complete end-to-end processing pipeline:
    1. Validates uploaded PDF.
    2. Extracts course headers, textbooks, and reference books rule-based.
    3. Stores syllabus, courses, and books in SQLite database.
    4. Generates official KSIT Books Indent Excel spreadsheet via template engine.
    5. Converts to PDF (LibreOffice primary, ReportLab fallback).
    6. Returns syllabus_id, summary counts, warnings, pdf_method, and download links.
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
        if e.error_code in ["EMPTY_FILE", "INVALID_FILE_TYPE"]:
            status_code = status.HTTP_400_BAD_REQUEST
        else:
            status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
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
        if c_raw.warnings:
            all_warnings.extend(c_raw.warnings)

        resolved_sem, warn = resolve_course_semester(c_raw.semester, c_raw.course_code)
        if warn:
            all_warnings.append(warn)
        if resolved_sem:
            semesters_found.append(resolved_sem)

        books, course_warnings = extract_books_for_course(c_raw)
        all_warnings.extend(course_warnings)

        extracted_courses.append(Course(
            course_code=c_raw.course_code,
            course_title=c_raw.course_title,
            semester=resolved_sem,
            books=books
        ))

    # 6. Overall semester
    # Mixed semesters: sorted unique list joined with ", " (e.g. "III, IV")
    if semesters_found:
        unique_sems = sorted(list(set(semesters_found)), key=lambda s: ROMAN_TO_ARABIC.get(s, 99))
        overall_semester = ", ".join(unique_sems)
    else:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error_code": "NO_SEMESTER_FOUND", "message": "No semester found anywhere in the syllabus"}
        )

    # 6B. Reject zero-book extractions instead of returning an empty Excel/PDF
    if sum(len(c.books) for c in extracted_courses) == 0:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error_code": "NO_BOOKS_FOUND",
                "message": "No textbook or reference book entries could be detected in this PDF. Please verify it contains a readable 'Suggested Learning Resources' or 'Textbooks' section."
            }
        )

    # 7. Store in SQLite Database
    syllabus_id = uuid.uuid4().hex
    safe_db_filename = filename.replace("/", "_").replace("\\", "_")

    db_syllabus = SyllabusModel(
        id=syllabus_id,
        filename=safe_db_filename,
        semester=overall_semester,
        status="completed"
    )
    db.add(db_syllabus)

    total_books = 0
    order_idx = 1
    for c in extracted_courses:
        db_course = CourseModel(
            syllabus_id=syllabus_id,
            course_code=c.course_code,
            course_title=c.course_title,
            semester=c.semester
        )
        db.add(db_course)
        db.flush()  # populate db_course.id

        # Order books: textbooks first, then references
        textbooks = [b for b in c.books if b.type == "text"]
        refbooks = [b for b in c.books if b.type == "reference"]
        ordered_c_books = textbooks + refbooks

        for b in ordered_c_books:
            db_book = BookModel(
                syllabus_id=syllabus_id,
                course_id=db_course.id,
                title=b.title,
                authors=b.authors,
                publisher=b.publisher,
                edition=b.edition,
                year=b.year,
                type=b.type,
                order_index=order_idx
            )
            db.add(db_book)
            order_idx += 1
            total_books += 1

    db.commit()

    # 8. Generate Excel and PDF using Template Engine
    template = IndentTemplate.load("ksit_books_indent")
    rows = prepare_indent_rows(extracted_courses, semester=overall_semester, class_strength=CLASS_STRENGTH)

    xlsx_path = STORAGE_DIR / f"Books_Indent_{syllabus_id}.xlsx"
    pdf_path = STORAGE_DIR / f"Books_Indent_{syllabus_id}.pdf"

    generate_books_indent_xlsx(template, rows, xlsx_path, department_name=DEPARTMENT_NAME)
    _, pdf_method, pdf_layout = generate_pdf_with_layout(xlsx_path, template, rows, pdf_path, department_name=DEPARTMENT_NAME)
    logger.info("Generated PDF for %s using method=%s pdf_layout=%s", syllabus_id, pdf_method, pdf_layout)

    # Record exports in database
    db_export_xlsx = ExportModel(
        syllabus_id=syllabus_id,
        format="xlsx",
        path=str(xlsx_path)
    )
    db_export_pdf = ExportModel(
        syllabus_id=syllabus_id,
        format="pdf",
        path=str(pdf_path)
    )
    db.add(db_export_xlsx)
    db.add(db_export_pdf)
    db.commit()

    return ProcessResponse(
        syllabus_id=syllabus_id,
        semester=overall_semester,
        course_count=len(extracted_courses),
        book_count=total_books,
        warnings=all_warnings,
        pdf_method=pdf_method,
        pdf_layout=pdf_layout,
        watermark_default=WATERMARK_ENABLED_DEFAULT,
        downloads=DownloadLinks(
            xlsx=f"/api/download/{syllabus_id}/xlsx",
            pdf=f"/api/download/{syllabus_id}/pdf"
        ),
        courses=extracted_courses
    )
