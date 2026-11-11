from typing import List, Literal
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


class ErrorResponse(BaseModel):
    """Standard error response contract."""
    error_code: str = Field(description="Machine-readable error identifier")
    message: str = Field(description="Human-readable error explanation")
