import io
import logging
import re
from typing import List, Dict, Any, Optional

import pdfplumber
import pymupdf

logger = logging.getLogger(__name__)


class PDFReadError(Exception):
    """Raised when PDF reading fails due to encryption, corruption, or invalid format."""
    def __init__(self, message: str, error_code: str = "UNREADABLE_PDF"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class PageData:
    """Represents extracted text and metadata for a single PDF page."""
    def __init__(self, page_number: int, text: str, tables: Optional[List[List[List[str]]]] = None):
        self.page_number = page_number
        self.text = text
        self.tables = tables or []


def _has_corrupted_symbol_lines(text: str) -> bool:
    """
    Checks if a page text has isolated lines consisting only of quotes, dashes, or punctuation.
    This is a hallmark of PDFMiner/pdfplumber vertical baseline displacement on symbol fonts,
    which splits words across lines.
    """
    if not text:
        return False
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped and re.match(r'^[\"“”’\'\-–—\s]+$', stripped):
            return True
    return False


def read_pdf(pdf_bytes: bytes) -> List[PageData]:
    """
    Extracts text and structure from a PDF byte buffer.
    Attempts extraction with pdfplumber first; falls back to PyMuPDF if pdfplumber fails,
    returns empty text, or produces corrupted/fragmented symbol lines.
    """
    if not pdf_bytes:
        raise PDFReadError("Uploaded file is empty (0 bytes)", error_code="EMPTY_FILE")

    # Fast header check for PDF signature (%PDF-)
    if not pdf_bytes.startswith(b"%PDF-"):
        raise PDFReadError("Uploaded file is not a valid PDF document", error_code="INVALID_FILE_TYPE")

    # 1. Primary extractor: pdfplumber
    try:
        pages_data = _read_with_pdfplumber(pdf_bytes)
        total_text_len = sum(len(p.text.strip()) for p in pages_data)
        has_corruption = any(_has_corrupted_symbol_lines(p.text) for p in pages_data)

        if total_text_len > 0 and not has_corruption:
            return pages_data

        if has_corruption:
            logger.warning("pdfplumber extracted corrupted symbol lines; falling back to PyMuPDF")
        else:
            logger.warning("pdfplumber extracted empty text; falling back to PyMuPDF")
    except PDFReadError:
        raise
    except Exception as exc:
        logger.warning("pdfplumber failed with %s; falling back to PyMuPDF", exc)

    # 2. Fallback extractor: PyMuPDF (fitz)
    try:
        pages_data = _read_with_pymupdf(pdf_bytes)
        total_text_len = sum(len(p.text.strip()) for p in pages_data)
        if total_text_len == 0:
            raise PDFReadError(
                "This PDF contains no extractable text. Scanned or image-only PDFs are not supported.",
                error_code="SCANNED_PDF_NOT_SUPPORTED"
            )
        return pages_data
    except PDFReadError:
        raise
    except Exception as exc:
        logger.error("PyMuPDF fallback failed with %s", exc)
        raise PDFReadError(
            f"PDF file could not be read or is corrupted: {str(exc)}",
            error_code="UNREADABLE_PDF"
        )


def _read_with_pdfplumber(pdf_bytes: bytes) -> List[PageData]:
    pages_data = []
    stream = io.BytesIO(pdf_bytes)
    try:
        with pdfplumber.open(stream) as pdf:
            for idx, page in enumerate(pdf.pages):
                page_text = page.extract_text(layout=False) or ""
                tables = []
                try:
                    extracted_tables = page.extract_tables()
                    if extracted_tables:
                        tables = extracted_tables
                except Exception:
                    pass
                pages_data.append(PageData(page_number=idx + 1, text=page_text, tables=tables))
    except Exception as e:
        err_msg = str(e).lower()
        if "password" in err_msg or "encrypt" in err_msg:
            raise PDFReadError("PDF is password protected and cannot be read", error_code="UNREADABLE_PDF")
        raise
    return pages_data


def _read_with_pymupdf(pdf_bytes: bytes) -> List[PageData]:
    pages_data = []
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        err_msg = str(e).lower()
        if "password" in err_msg or "encrypt" in err_msg:
            raise PDFReadError("PDF is password protected and cannot be read", error_code="UNREADABLE_PDF")
        raise PDFReadError(f"Cannot open PDF: {str(e)}", error_code="UNREADABLE_PDF")

    if doc.is_encrypted or doc.needs_pass:
        doc.close()
        raise PDFReadError("PDF is password protected and cannot be read", error_code="UNREADABLE_PDF")

    try:
        for idx in range(len(doc)):
            page = doc[idx]
            page_text = page.get_text("text") or ""
            pages_data.append(PageData(page_number=idx + 1, text=page_text))
    finally:
        doc.close()

    return pages_data
