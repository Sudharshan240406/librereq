from typing import List, Literal, Dict
from pydantic import BaseModel, Field


class Book(BaseModel):
    """Represents a single extracted textbook or reference book."""
    title: str = Field(default="", description="Book title as printed")
    authors: str = Field(default="", description="Author name(s)")
    publisher: str = Field(default="", description="Publisher name")
    edition: str = Field(default="", description="Book edition if present")
    year: str = Field(default="", description="Publication year if present")
    type: Literal["text", "reference"] = Field(
        description="Classification: text book or reference book"
    )


class Course(BaseModel):
    """Represents a course with its metadata and book requirements."""
    course_code: str = Field(description="VTU Course Code, e.g. BCS501")
    course_title: str = Field(description="Course Title, e.g. Software Engineering & Project Management")
    semester: str = Field(description="Course semester in Roman numeral, e.g. V")
    books: List[Book] = Field(default_factory=list, description="List of textbooks and reference books")


class SyllabusExtractResponse(BaseModel):
    """Output contract for syllabus extraction endpoint."""
    semester: str = Field(description="Overall syllabus semester in Roman numeral")
    class_strength: int = Field(default=180, description="KSIT class strength")
    courses: List[Course] = Field(default_factory=list, description="Extracted courses")
    warnings: List[str] = Field(default_factory=list, description="Extraction warnings or anomalies")


class DownloadLinks(BaseModel):
    """Download links for generated Excel and PDF exports."""
    xlsx: str = Field(description="URL to download generated Excel (.xlsx) file")
    pdf: str = Field(description="URL to download generated PDF (.pdf) file")


class ProcessResponse(BaseModel):
    """Output contract for syllabus processing endpoint (/api/process)."""
    syllabus_id: str = Field(description="Unique syllabus processing identifier")
    semester: str = Field(description="Detected semester, e.g. V")
    course_count: int = Field(description="Total courses extracted")
    book_count: int = Field(description="Total books extracted")
    warnings: List[str] = Field(default_factory=list, description="Extraction warnings")
    pdf_method: str = Field(description="Engine used to produce PDF: 'libreoffice' or 'reportlab'")
    pdf_layout: str = Field(default="normal", description="PDF layout mode: 'normal' or 'fit_width'")
    watermark_default: bool = Field(default=True, description="Default watermark setting for PDF downloads")
    downloads: DownloadLinks = Field(description="Direct download links")
    courses: List[Course] = Field(default_factory=list, description="Extracted courses and books for preview")


class ErrorResponse(BaseModel):
    """Standard error response contract."""
    error_code: str = Field(description="Machine-readable error identifier")
    message: str = Field(description="Human-readable error explanation")
