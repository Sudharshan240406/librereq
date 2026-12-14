import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch

from app.services.template_engine import IndentTemplate

logger = logging.getLogger(__name__)

# Concurrency lock to ensure only ONE LibreOffice conversion runs at a time
_libreoffice_lock = threading.Lock()


def find_libreoffice_executable() -> Optional[str]:
    """
    Finds the LibreOffice headless executable (soffice).
    Checks PATH first, then standard Windows installation locations.
    """
    cmd = shutil.which("soffice") or shutil.which("libreoffice")
    if cmd:
        return cmd

    windows_paths = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for p in windows_paths:
        if os.path.exists(p):
            return p

    return None


def is_libreoffice_available() -> bool:
    """Returns True if LibreOffice executable is available on this system."""
    return find_libreoffice_executable() is not None


def pdf_has_all_columns(pdf_path: Path) -> bool:
    """
    Verifies with PyMuPDF that page 1 contains both 'Sl' (leftmost column)
    and 'Principal' (rightmost column), confirming all 11 columns fit on one page width.
    """
    try:
        import fitz
        doc = fitz.open(str(pdf_path))
        if len(doc) == 0:
            doc.close()
            return False
        page1_text = doc[0].get_text()
        doc.close()
        return ("Sl" in page1_text) and ("Principal" in page1_text)
    except Exception as exc:
        logger.warning("Could not inspect PDF %s for column completeness: %s", pdf_path, exc)
        return False


def _make_fit_width_copy(xlsx_path: Path, target_xlsx_path: Path) -> None:
    """
    Creates a temporary copy of the Excel workbook with fit-to-1-page-wide scaling
    (fitToPage=True, fitToWidth=1, fitToHeight=0, scale unset) so LibreOffice fits
    all 11 columns across one A4 landscape page width regardless of installed fonts.
    """
    import openpyxl

    wb = openpyxl.load_workbook(str(xlsx_path))
    ws = wb.active
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.scale = None
    wb.save(str(target_xlsx_path))
    wb.close()


def convert_xlsx_with_libreoffice(
    xlsx_path: Path,
    output_pdf_path: Path,
    timeout_seconds: int = 60,
    fit_width: bool = False,
) -> bool:
    """
    Attempts to convert an Excel workbook to PDF using headless LibreOffice.
    Hardened with:
    - Unique -env:UserInstallation temporary directory per conversion.
    - 60 s subprocess timeout.
    - Concurrency lock (allow only ONE conversion at a time).
    - Optional fit_width=True mode using a temporary workbook copy.
    Returns True if conversion succeeds, False otherwise.
    """
    soffice = find_libreoffice_executable()
    if not soffice:
        logger.info("LibreOffice executable not found; skipping headless conversion.")
        return False

    out_dir = str(output_pdf_path.parent.resolve())
    temp_profile_dir = Path(tempfile.mkdtemp(prefix="lo_profile_"))
    input_xlsx = xlsx_path
    if fit_width:
        input_xlsx = temp_profile_dir / f"{xlsx_path.stem}_fit_width.xlsx"

    try:
        if fit_width:
            _make_fit_width_copy(xlsx_path, input_xlsx)

        user_url = temp_profile_dir.resolve().as_uri()
        cmd = [
            soffice,
            f"-env:UserInstallation={user_url}",
            "--headless",
            "--convert-to",
            "pdf:calc_pdf_Export",
            "--outdir",
            out_dir,
            str(input_xlsx.resolve())
        ]

        with _libreoffice_lock:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout_seconds,
                check=False
            )

        if res.returncode == 0:
            expected_converted_name = input_xlsx.stem + ".pdf"
            converted_file = output_pdf_path.parent / expected_converted_name
            if converted_file.exists() and converted_file.stat().st_size > 0:
                if converted_file.resolve() != output_pdf_path.resolve():
                    shutil.move(str(converted_file), str(output_pdf_path))
                return True
        logger.warning(
            "LibreOffice conversion failed with code %s: %s",
            res.returncode,
            res.stderr.decode("utf-8", errors="ignore")
        )
    except subprocess.TimeoutExpired:
        logger.warning("LibreOffice conversion timed out after %d seconds.", timeout_seconds)
    except Exception as exc:
        logger.warning("LibreOffice conversion raised exception: %s", exc)
    finally:
        shutil.rmtree(temp_profile_dir, ignore_errors=True)

    return False


def count_data_rows_on_last_pdf_page(pdf_path: Path, rows: List[Dict[str, Any]]) -> int:
    """
    Reads the last page of the PDF and counts how many data rows (books) appear on it.
    """
    try:
        import fitz
        doc = fitz.open(str(pdf_path))
        if len(doc) == 0:
            return 0
        last_page = doc[-1]
        txt = last_page.get_text()
        doc.close()
    except Exception as exc:
        logger.warning("Could not read last page of PDF %s: %s", pdf_path, exc)
        return 0

    found_count = 0
    for r in rows:
        sl = str(r.get("sl_no", "")).strip()
        title = str(r.get("title", "")).strip()
        matched = False
        if sl and re.search(r'(?:^|\s)' + re.escape(sl) + r'(?:\s|$)', txt):
            matched = True
        elif title and len(title) >= 8 and title[:25] in txt:
            matched = True
        if matched:
            found_count += 1

    return found_count


def generate_pdf_with_reportlab(
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_pdf_path: Path,
    department_name: Optional[str] = None,
    break_before_last_rows: int = 0
) -> Path:
    """
    Generates a PDF using ReportLab mirroring the Excel layout and template JSON.
    Supports inserting a page break before the last k data rows.
    """
    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    # Landscape A4: 841.89 x 595.27 points
    page_width, page_height = landscape(A4)
    margin = 18.0  # 0.25 inch narrow margin
    printable_width = page_width - (2 * margin)

    doc = SimpleDocTemplate(
        str(output_pdf_path),
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin
    )

    styles = getSampleStyleSheet()
    normal_style = styles["Normal"]
    normal_style.fontName = "Times-Roman"

    # Proportional column widths based on template width units
    total_template_width = sum(c.get("width", 15) for c in template.columns)
    col_widths = [(c.get("width", 15) / total_template_width) * printable_width for c in template.columns]

    # Cell paragraph styles
    title_style = ParagraphStyle(
        "PDFTitle",
        fontName="Times-Bold",
        fontSize=12,
        leading=14,
        alignment=1  # Centered
    )
    dept_style = ParagraphStyle(
        "PDFDept",
        fontName="Times-Bold",
        fontSize=11,
        leading=13,
        alignment=0  # Left
    )
    banner_style = ParagraphStyle(
        "PDFBanner",
        fontName="Times-Bold",
        fontSize=10,
        leading=12,
        alignment=1  # Centered
    )
    header_style = ParagraphStyle(
        "PDFHeader",
        fontName="Times-Bold",
        fontSize=9,
        leading=11,
        alignment=1  # Centered
    )
    data_style = ParagraphStyle(
        "PDFData",
        fontName="Times-Roman",
        fontSize=8.5,
        leading=10,
        alignment=1  # Centered
    )
    sig_style = ParagraphStyle(
        "PDFSig",
        fontName="Times-Bold",
        fontSize=10,
        leading=12,
        alignment=1  # Centered
    )

    col_keys = [c["key"] for c in template.columns]

    def build_header_rows():
        h1 = [
            Paragraph("Sl. No.", header_style),
            Paragraph("Title/s", header_style),
            Paragraph("Author/s", header_style),
            Paragraph("Publisher/ Edition/ Year", header_style),
            Paragraph("Text book/<br/>Reference", header_style),
            Paragraph("Sem and Class<br/>Strength", header_style),
            Paragraph("No. of Copies<br/>Requested", header_style),
            Paragraph("No. of Copies Available /<br/>Issue/ Book Bank", header_style),
            "",
            Paragraph("No. of Copies Recommended", header_style),
            "",
        ]
        h2 = [
            "", "", "", "", "", "", "",
            "", "",
            Paragraph("Chief Librarian", header_style),
            Paragraph("Principal", header_style),
        ]
        return h1, h2

    sig_row = (
        [Paragraph("HOD", sig_style), ""] +
        [Paragraph("Chief Librarian", sig_style), "", ""] +
        [""] +
        [Paragraph("Principal", sig_style), "", "", "", ""]
    )

    elements = []

    if break_before_last_rows > 0 and len(rows) > break_before_last_rows:
        split_idx = len(rows) - break_before_last_rows
        part1_rows = rows[:split_idx]
        part2_rows = rows[split_idx:]

        # Table 1: Title, Dept, Banners, Headers, part1_rows
        t1_data = []
        t1_styles = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]
        for idx, t_item in enumerate(template.title_rows):
            t1_data.append([Paragraph(t_item["text"], title_style)] + [""] * 10)
            t1_styles.append(("SPAN", (0, idx), (10, idx)))

        dept_info = template.department_line
        dept_text_template = dept_info.get("text", "Department: {department_name}")
        dept_val = department_name or dept_info.get("default_department", "Computer Science & Engineering")
        dept_full = dept_text_template.format(department_name=dept_val)
        t1_data.append([Paragraph(dept_full, dept_style)] + [""] * 10)
        t1_styles.append(("SPAN", (0, 3), (4, 3)))
        t1_styles.append(("LINEBELOW", (0, 3), (10, 3), 1, colors.black))

        t1_data.append(
            [Paragraph("To be filled by the Department", banner_style)] + [""] * 6 +
            [Paragraph("To be filled by the Library", banner_style)] + [""] * 3
        )
        t1_styles.append(("SPAN", (0, 4), (6, 4)))
        t1_styles.append(("SPAN", (7, 4), (10, 4)))
        t1_styles.append(("GRID", (0, 4), (10, 4), 0.5, colors.black))

        h1, h2 = build_header_rows()
        t1_data.append(h1)
        t1_data.append(h2)
        for c_idx in range(7):
            t1_styles.append(("SPAN", (c_idx, 5), (c_idx, 6)))
        t1_styles.append(("SPAN", (7, 5), (8, 6)))
        t1_styles.append(("SPAN", (9, 5), (10, 5)))
        t1_styles.append(("GRID", (0, 5), (10, 6), 0.5, colors.black))

        data1_start = len(t1_data)
        for r in part1_rows:
            row_cells = []
            for key in col_keys:
                val = str(r.get(key, ""))
                row_cells.append(Paragraph(val, data_style) if val else "")
            t1_data.append(row_cells)
        data1_end = len(t1_data) - 1
        t1_styles.append(("GRID", (0, data1_start), (10, data1_end), 0.5, colors.black))

        t1 = Table(t1_data, colWidths=col_widths, repeatRows=7)
        t1.setStyle(TableStyle(t1_styles))
        elements.append(t1)
        elements.append(PageBreak())

        # Table 2: Headers, part2_rows, Signature
        t2_data = []
        t2_styles = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]
        h2_1, h2_2 = build_header_rows()
        t2_data.append(h2_1)
        t2_data.append(h2_2)
        for c_idx in range(7):
            t2_styles.append(("SPAN", (c_idx, 0), (c_idx, 1)))
        t2_styles.append(("SPAN", (7, 0), (8, 1)))
        t2_styles.append(("SPAN", (9, 0), (10, 0)))
        t2_styles.append(("GRID", (0, 0), (10, 1), 0.5, colors.black))

        data2_start = len(t2_data)
        for r in part2_rows:
            row_cells = []
            for key in col_keys:
                val = str(r.get(key, ""))
                row_cells.append(Paragraph(val, data_style) if val else "")
            t2_data.append(row_cells)
        data2_end = len(t2_data) - 1
        t2_styles.append(("GRID", (0, data2_start), (10, data2_end), 0.5, colors.black))

        sig_idx2 = len(t2_data)
        t2_data.append(sig_row)
        t2_styles.append(("SPAN", (0, sig_idx2), (1, sig_idx2)))
        t2_styles.append(("SPAN", (2, sig_idx2), (4, sig_idx2)))
        t2_styles.append(("SPAN", (6, sig_idx2), (10, sig_idx2)))
        t2_styles.append(("BOTTOMPADDING", (0, sig_idx2), (10, sig_idx2), 10))
        t2_styles.append(("TOPPADDING", (0, sig_idx2), (10, sig_idx2), 30))

        t2 = Table(t2_data, colWidths=col_widths, repeatRows=2)
        t2.setStyle(TableStyle(t2_styles))
        elements.append(t2)
    else:
        table_data = []
        table_styles = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]

        for idx, t_item in enumerate(template.title_rows):
            row = [Paragraph(t_item["text"], title_style)] + [""] * 10
            table_data.append(row)
            table_styles.append(("SPAN", (0, idx), (10, idx)))

        dept_info = template.department_line
        dept_text_template = dept_info.get("text", "Department: {department_name}")
        dept_val = department_name or dept_info.get("default_department", "Computer Science & Engineering")
        dept_full = dept_text_template.format(department_name=dept_val)
        dept_row = [Paragraph(dept_full, dept_style)] + [""] * 10
        table_data.append(dept_row)
        table_styles.append(("SPAN", (0, 3), (4, 3)))
        table_styles.append(("LINEBELOW", (0, 3), (10, 3), 1, colors.black))

        banner_row = (
            [Paragraph("To be filled by the Department", banner_style)] + [""] * 6 +
            [Paragraph("To be filled by the Library", banner_style)] + [""] * 3
        )
        table_data.append(banner_row)
        table_styles.append(("SPAN", (0, 4), (6, 4)))
        table_styles.append(("SPAN", (7, 4), (10, 4)))
        table_styles.append(("GRID", (0, 4), (10, 4), 0.5, colors.black))

        h_row_1, h_row_2 = build_header_rows()
        table_data.append(h_row_1)
        table_data.append(h_row_2)
        for c_idx in range(7):
            table_styles.append(("SPAN", (c_idx, 5), (c_idx, 6)))
        table_styles.append(("SPAN", (7, 5), (8, 6)))
        table_styles.append(("SPAN", (9, 5), (10, 5)))
        table_styles.append(("GRID", (0, 5), (10, 6), 0.5, colors.black))

        data_start_idx = len(table_data)
        for r in rows:
            row_cells = []
            for key in col_keys:
                val = str(r.get(key, ""))
                row_cells.append(Paragraph(val, data_style) if val else "")
            table_data.append(row_cells)

        data_end_idx = len(table_data) - 1
        table_styles.append(("GRID", (0, data_start_idx), (10, data_end_idx), 0.5, colors.black))

        sig_row_idx = len(table_data)
        table_data.append(sig_row)
        table_styles.append(("SPAN", (0, sig_row_idx), (1, sig_row_idx)))
        table_styles.append(("SPAN", (2, sig_row_idx), (4, sig_row_idx)))
        table_styles.append(("SPAN", (6, sig_row_idx), (10, sig_row_idx)))
        table_styles.append(("BOTTOMPADDING", (0, sig_row_idx), (10, sig_row_idx), 10))
        table_styles.append(("TOPPADDING", (0, sig_row_idx), (10, sig_row_idx), 30))

        t = Table(table_data, colWidths=col_widths, repeatRows=7)
        t.setStyle(TableStyle(table_styles))
        elements.append(t)

    doc.build(elements)
    return output_pdf_path


def generate_pdf_with_layout(
    xlsx_path: Path,
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_pdf_path: Path,
    department_name: Optional[str] = None
) -> Tuple[Path, str, str]:
    """
    Primary: converts .xlsx with LibreOffice headless.
    Safety net: checks page 1 with PyMuPDF for both 'Sl' and 'Principal'. If missing,
    retries using a temporary fit-to-width copy (fitToPage=True, fitToWidth=1, fitToHeight=0).
    Fallback: draws PDF using ReportLab from template and row data.
    Ensures the signature row shares the last page with at least 2 data rows
    by inserting manual page breaks if necessary (up to 5 attempts).
    Returns (pdf_path, pdf_method, pdf_layout) where pdf_layout is 'normal' or 'fit_width'.
    """
    from app.services.excel_generator import generate_books_indent_xlsx

    # 1. Try LibreOffice
    soffice = find_libreoffice_executable()
    if soffice:
        try:
            pdf_layout = "normal"
            converted = convert_xlsx_with_libreoffice(xlsx_path, output_pdf_path, fit_width=False)
            if converted and not pdf_has_all_columns(output_pdf_path):
                logger.warning(
                    "Normal LibreOffice PDF %s missing 'Sl' or 'Principal' on page 1; retrying with fit_width safety net",
                    output_pdf_path.name
                )
                pdf_layout = "fit_width"
                converted = convert_xlsx_with_libreoffice(xlsx_path, output_pdf_path, fit_width=True)
                if converted and not pdf_has_all_columns(output_pdf_path):
                    logger.warning("fit_width LibreOffice PDF also failed column completeness check; falling back to ReportLab")
                    converted = False

            if converted:
                use_fit_width = (pdf_layout == "fit_width")
                data_count = count_data_rows_on_last_pdf_page(output_pdf_path, rows)
                logger.info("Initial LibreOffice PDF (%s) produced with %d data rows on last page", pdf_layout, data_count)

                k = 2
                attempts = 1
                max_attempts = 5
                while data_count < 2 and attempts < max_attempts and k <= len(rows):
                    logger.info(
                        "Last page has %d data rows (< 2). Attempt %d (%s): inserting page break before last %d data rows",
                        data_count, attempts + 1, pdf_layout, k
                    )
                    generate_books_indent_xlsx(
                        template,
                        rows,
                        xlsx_path,
                        department_name=department_name,
                        break_before_last_rows=k
                    )
                    if convert_xlsx_with_libreoffice(xlsx_path, output_pdf_path, fit_width=use_fit_width):
                        data_count = count_data_rows_on_last_pdf_page(output_pdf_path, rows)
                        logger.info("Attempt %d (%s) produced PDF with %d data rows on last page", attempts + 1, pdf_layout, data_count)
                        if data_count >= 2:
                            break
                    k += 1
                    attempts += 1

                logger.info("LibreOffice PDF complete: method=libreoffice pdf_layout=%s", pdf_layout)
                return output_pdf_path, "libreoffice", pdf_layout
        except Exception as exc:
            logger.warning("LibreOffice conversion failed or raised exception: %s; falling back to ReportLab", exc)

    # 2. Fallback: ReportLab
    generate_pdf_with_reportlab(template, rows, output_pdf_path, department_name=department_name)
    data_count = count_data_rows_on_last_pdf_page(output_pdf_path, rows)
    logger.info("Initial ReportLab PDF produced with %d data rows on last page", data_count)

    k = 2
    attempts = 1
    max_attempts = 5
    while data_count < 2 and attempts < max_attempts and k <= len(rows):
        logger.info("ReportLab attempt %d: breaking before last %d data rows", attempts + 1, k)
        generate_pdf_with_reportlab(
            template,
            rows,
            output_pdf_path,
            department_name=department_name,
            break_before_last_rows=k
        )
        data_count = count_data_rows_on_last_pdf_page(output_pdf_path, rows)
        if data_count >= 2:
            break
        k += 1
        attempts += 1

    logger.info("ReportLab PDF complete: method=reportlab pdf_layout=fit_width")
    return output_pdf_path, "reportlab", "fit_width"


def generate_pdf(
    xlsx_path: Path,
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_pdf_path: Path,
    department_name: Optional[str] = None
) -> Tuple[Path, str]:
    """Backwards-compatible 2-tuple wrapper around generate_pdf_with_layout."""
    path, method, _ = generate_pdf_with_layout(
        xlsx_path, template, rows, output_pdf_path, department_name=department_name
    )
    return path, method
