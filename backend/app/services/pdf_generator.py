import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch

from app.services.template_engine import IndentTemplate

logger = logging.getLogger(__name__)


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


def convert_xlsx_with_libreoffice(xlsx_path: Path, output_pdf_path: Path) -> bool:
    """
    Attempts to convert an Excel workbook to PDF using headless LibreOffice.
    Returns True if conversion succeeds, False otherwise.
    """
    soffice = find_libreoffice_executable()
    if not soffice:
        logger.info("LibreOffice executable not found; skipping headless conversion.")
        return False

    out_dir = str(output_pdf_path.parent.resolve())
    try:
        cmd = [
            soffice,
            "--headless",
            "--convert-to",
            "pdf:calc_pdf_Export",
            "--outdir",
            out_dir,
            str(xlsx_path.resolve())
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False)
        if res.returncode == 0:
            expected_converted_name = xlsx_path.stem + ".pdf"
            converted_file = output_pdf_path.parent / expected_converted_name
            if converted_file.exists() and converted_file.stat().st_size > 0:
                if converted_file != output_pdf_path:
                    shutil.move(str(converted_file), str(output_pdf_path))
                return True
        logger.warning("LibreOffice conversion failed with code %s: %s", res.returncode, res.stderr.decode("utf-8", errors="ignore"))
    except Exception as exc:
        logger.warning("LibreOffice conversion raised exception: %s", exc)

    return False


def generate_pdf_with_reportlab(
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_pdf_path: Path,
    department_name: Optional[str] = None
) -> Path:
    """
    Generates a PDF using ReportLab mirroring the Excel layout and template JSON.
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

    table_data = []
    table_styles = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]

    # 1. Title rows (rows 0, 1, 2 in table)
    for idx, t_item in enumerate(template.title_rows):
        row = [Paragraph(t_item["text"], title_style)] + [""] * 10
        table_data.append(row)
        table_styles.append(("SPAN", (0, idx), (10, idx)))

    # 2. Department row (row 3 in table)
    dept_info = template.department_line
    dept_text_template = dept_info.get("text", "Department: {department_name}")
    dept_val = department_name or dept_info.get("default_department", "Computer Science & Engineering")
    dept_full = dept_text_template.format(department_name=dept_val)
    dept_row = [Paragraph(dept_full, dept_style)] + [""] * 10
    table_data.append(dept_row)
    table_styles.append(("SPAN", (0, 3), (4, 3)))
    table_styles.append(("LINEBELOW", (0, 3), (10, 3), 1, colors.black))

    # 3. Banner row (row 4 in table)
    banner_row = (
        [Paragraph("To be filled by the Department", banner_style)] + [""] * 6 +
        [Paragraph("To be filled by the Library", banner_style)] + [""] * 3
    )
    table_data.append(banner_row)
    table_styles.append(("SPAN", (0, 4), (6, 4)))
    table_styles.append(("SPAN", (7, 4), (10, 4)))
    table_styles.append(("GRID", (0, 4), (10, 4), 0.5, colors.black))

    # 4. Header rows (rows 5 and 6 in table)
    # Row 5 (headers top)
    h_row_1 = [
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
    # Row 6 (headers bottom)
    h_row_2 = [
        "", "", "", "", "", "", "",
        "", "",
        Paragraph("Chief Librarian", header_style),
        Paragraph("Principal", header_style),
    ]
    table_data.append(h_row_1)
    table_data.append(h_row_2)

    # Merges for headers
    # A..G vertically merged across rows 5 & 6
    for c_idx in range(7):
        table_styles.append(("SPAN", (c_idx, 5), (c_idx, 6)))
    # H6:I7 (cols 7 and 8)
    table_styles.append(("SPAN", (7, 5), (8, 6)))
    # J6:K6 (cols 9 and 10 on row 5)
    table_styles.append(("SPAN", (9, 5), (10, 5)))
    table_styles.append(("GRID", (0, 5), (10, 6), 0.5, colors.black))

    # 5. Data rows (start at row 7 in table)
    col_keys = [c["key"] for c in template.columns]
    data_start_idx = len(table_data)

    for r in rows:
        row_cells = []
        for key in col_keys:
            val = str(r.get(key, ""))
            row_cells.append(Paragraph(val, data_style) if val else "")
        table_data.append(row_cells)

    data_end_idx = len(table_data) - 1
    table_styles.append(("GRID", (0, data_start_idx), (10, data_end_idx), 0.5, colors.black))

    # 6. Signature row (row after data, no borders, tall space)
    sig_row_idx = len(table_data)
    sig_row = (
        [Paragraph("HOD", sig_style), ""] +
        [Paragraph("Chief Librarian", sig_style), "", ""] +
        [""] +
        [Paragraph("Principal", sig_style), "", "", "", ""]
    )
    table_data.append(sig_row)
    # A:B (cols 0, 1)
    table_styles.append(("SPAN", (0, sig_row_idx), (1, sig_row_idx)))
    # C:E (cols 2, 3, 4)
    table_styles.append(("SPAN", (2, sig_row_idx), (4, sig_row_idx)))
    # G:K (cols 6, 7, 8, 9, 10)
    table_styles.append(("SPAN", (6, sig_row_idx), (10, sig_row_idx)))
    table_styles.append(("BOTTOMPADDING", (0, sig_row_idx), (10, sig_row_idx), 10))
    table_styles.append(("TOPPADDING", (0, sig_row_idx), (10, sig_row_idx), 30))

    t = Table(table_data, colWidths=col_widths, repeatRows=7)
    t.setStyle(TableStyle(table_styles))

    elements = [t]
    doc.build(elements)
    return output_pdf_path


def generate_pdf(
    xlsx_path: Path,
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_pdf_path: Path,
    department_name: Optional[str] = None
) -> Tuple[Path, str]:
    """
    Primary: converts .xlsx with LibreOffice headless.
    Fallback: draws PDF using ReportLab from template and row data.
    Returns (pdf_path, pdf_method) where pdf_method is 'libreoffice' or 'reportlab'.
    """
    # 1. Try LibreOffice
    if convert_xlsx_with_libreoffice(xlsx_path, output_pdf_path):
        return output_pdf_path, "libreoffice"

    # 2. Fallback: ReportLab
    generate_pdf_with_reportlab(template, rows, output_pdf_path, department_name=department_name)
    return output_pdf_path, "reportlab"
