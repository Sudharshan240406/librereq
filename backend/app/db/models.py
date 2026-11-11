from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class SyllabusModel(Base):
    """Stores metadata for uploaded and processed syllabus documents."""
    __tablename__ = "syllabi"

    id = Column(String(36), primary_key=True)
    filename = Column(String(255), nullable=False)
    semester = Column(String(20), nullable=False)
    status = Column(String(50), default="completed", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    courses = relationship("CourseModel", back_populates="syllabus", cascade="all, delete-orphan")
    books = relationship("BookModel", back_populates="syllabus", cascade="all, delete-orphan")
    exports = relationship("ExportModel", back_populates="syllabus", cascade="all, delete-orphan")


class CourseModel(Base):
    """Stores courses associated with a syllabus."""
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    syllabus_id = Column(String(36), ForeignKey("syllabi.id"), nullable=False)
    course_code = Column(String(50), nullable=False)
    course_title = Column(String(255), nullable=False)
    semester = Column(String(20), nullable=False)

    syllabus = relationship("SyllabusModel", back_populates="courses")
    books = relationship("BookModel", back_populates="course", cascade="all, delete-orphan")


class BookModel(Base):
    """Stores extracted textbooks and reference books."""
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, autoincrement=True)
    syllabus_id = Column(String(36), ForeignKey("syllabi.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    title = Column(Text, nullable=False, default="")
    authors = Column(Text, nullable=False, default="")
    publisher = Column(Text, nullable=False, default="")
    edition = Column(String(100), nullable=False, default="")
    year = Column(String(20), nullable=False, default="")
    type = Column(String(20), nullable=False)  # "text" or "reference"
    order_index = Column(Integer, nullable=False, default=0)

    syllabus = relationship("SyllabusModel", back_populates="books")
    course = relationship("CourseModel", back_populates="books")


class ExportModel(Base):
    """Stores generated export artifacts (Excel and PDF)."""
    __tablename__ = "exports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    syllabus_id = Column(String(36), ForeignKey("syllabi.id"), nullable=False)
    format = Column(String(10), nullable=False)  # "xlsx" or "pdf"
    path = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    syllabus = relationship("SyllabusModel", back_populates="exports")
