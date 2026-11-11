import math
from pathlib import Path
from typing import List, Dict, Any, Optional

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from app.services.template_engine import IndentTemplate


def _get_font(font_def: Dict[str, Any]) -> Font:
    return Font(
        name=font_def.get("name", "Times New Roman"),
        size=font_def.get("size", 12),
        bold=font_def.get("bold", False),
        italic=font_def.get("italic", False)
    )


def _thin_border() -> Border:
    thin = Side(border_style="thin", color="000000")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _apply_border_to_range(ws, cell_range: str, border: Border):
    """Applies border to every cell within a merged or single cell range."""
    for row in ws[cell_range]:
        for cell in row:
            cell.border = border


def _calculate_row_height(row_data: Dict[str, Any], col_widths: Dict[str, float]) -> float:
    """
    Estimates row height based on text wrapping across columns.
    Base height 24pt, scales with max estimated lines.
    """
    max_lines = 1
    for key, text in row_data.items():
        if not text or not isinstance(text, str):
            continue
        # Approximate width from key
        w = 20
        if key == "title":
            w = col_widths.get("B", 34)
        elif key == "authors":
            w = col_widths.get("C", 24)
        elif key == "pub_ed_year":
            w = col_widths.get("D", 30)

        # Estimate line count: text length / usable chars per line
        chars_per_line = max(10, int(w * 0.95))
        lines = 0
        for segment in text.split("\n"):
            lines += max(1, math.ceil(len(segment) / chars_per_line))
        if lines > max_lines:
            max_lines = lines

    # Approx 15 points per line with padding
    return max(24.0, max_lines * 15.0 + 8.0)


def generate_books_indent_xlsx(
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_path: Path,
    department_name: Optional[str] = None
) -> Path:
    """
    Generates the official KSIT Books Indent Excel spreadsheet from template and row data.
    Strictly follows the template JSON specification and KSIT form rules.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Books Indent"

    # 1. Page Setup
    ps = template.page_setup
    ws.page_setup.orientation = ps.get("orientation", "landscape")
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.print_title_rows = ps.get("print_title_rows", "6:7")

    margins = ps.get("margins", {})
    ws.page_margins.left = margins.get("left", 0.25)
    ws.page_margins.right = margins.get("right", 0.25)
    ws.page_margins.top = margins.get("top", 0.5)
    ws.page_margins.bottom = margins.get("bottom", 0.5)
    ws.page_margins.header = margins.get("header", 0.3)
    ws.page_margins.footer = margins.get("footer", 0.3)

    # 2. Fonts from template
    fonts = template.fonts
    f_title = _get_font(fonts.get("title", {"name": "Times New Roman", "size": 14, "bold": True}))
    f_dept = _get_font(fonts.get("department", {"name": "Times New Roman", "size": 12, "bold": True}))
    f_banner = _get_font(fonts.get("banner", {"name": "Times New Roman", "size": 12, "bold": True}))
    f_header = _get_font(fonts.get("header", {"name": "Times New Roman", "size": 11, "bold": True}))
    f_data = _get_font(fonts.get("data", {"name": "Times New Roman", "size": 12, "bold": False}))
    f_sig = _get_font(fonts.get("signature", {"name": "Times New Roman", "size": 12, "bold": True}))

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center")
    thin_border = _thin_border()

    # Column widths map
    col_widths = {c["col"]: float(c.get("width", 15)) for c in template.columns}
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width

    # 3. Rows 1-3: Title Block (merged A:K, centered, Times New Roman 14 bold)
    for t_item in template.title_rows:
        r_num = t_item["row"]
        merge_range = t_item["merge"]
        ws.merge_cells(merge_range)
        top_cell = ws.cell(row=r_num, column=1, value=t_item["text"])
        top_cell.font = f_title
        top_cell.alignment = center_align
        ws.row_dimensions[r_num].height = 22

    # 4. Row 4: Department Line (merged A4:E4, left aligned, bottom border)
    dept_info = template.department_line
    d_row = dept_info.get("row", 4)
    d_merge = dept_info.get("merge", "A4:E4")
    dept_text_template = dept_info.get("text", "Department: {department_name}")
    dept_val = department_name or dept_info.get("default_department", "Computer Science & Engineering")
    dept_full_text = dept_text_template.format(department_name=dept_val)

    ws.merge_cells(d_merge)
    d_cell = ws.cell(row=d_row, column=1, value=dept_full_text)
    d_cell.font = f_dept
    d_cell.alignment = left_align
    ws.row_dimensions[d_row].height = 20

    # Bottom border on row 4
    bottom_side = Side(border_style="thin", color="000000")
    for col_idx in range(1, 12):
        ws.cell(row=d_row, column=col_idx).border = Border(bottom=bottom_side)

    # 5. Row 5: Banners (A5:G5 'To be filled by the Department', H5:K5 'To be filled by the Library')
    for b_item in template.banners:
        b_range = b_item["range"]
        ws.merge_cells(b_range)
        # Parse top-left cell of range
        top_left = b_range.split(":")[0]
        cell = ws[top_left]
        cell.value = b_item["text"]
        cell.font = f_banner
        cell.alignment = center_align
        _apply_border_to_range(ws, b_range, thin_border)
    ws.row_dimensions[5].height = 22

    # 6. Rows 6-7: Header Rows
    h_info = template.header_rows
    for c_item in h_info.get("cells", []):
        if "merge" in c_item:
            m_range = c_item["merge"]
            ws.merge_cells(m_range)
            top_left = m_range.split(":")[0]
            cell = ws[top_left]
            cell.value = c_item["text"]
            cell.font = f_header
            cell.alignment = center_align
            _apply_border_to_range(ws, m_range, thin_border)
        elif "cell" in c_item:
            c_coord = c_item["cell"]
            cell = ws[c_coord]
            cell.value = c_item["text"]
            cell.font = f_header
            cell.alignment = center_align
            cell.border = thin_border

    ws.row_dimensions[6].height = 26
    ws.row_dimensions[7].height = 24

    # 7. Data rows from row 8
    start_row = template.data_start_row
    col_keys = [c["key"] for c in template.columns]

    current_row = start_row
    for r_data in rows:
        ws.row_dimensions[current_row].height = _calculate_row_height(r_data, col_widths)
        for col_idx, key in enumerate(col_keys, start=1):
            val = r_data.get(key, "")
            cell = ws.cell(row=current_row, column=col_idx, value=val if val != "" else None)
            cell.font = f_data
            cell.alignment = center_align
            cell.border = thin_border
        current_row += 1

    # 8. Signature row after the last data row (no borders, tall row for signing)
    last_data_row = current_row - 1
    sig_info = template.signature_row
    offset = sig_info.get("offset_from_last_data", 1)
    sig_row_num = last_data_row + offset
    sig_height = sig_info.get("row_height", 50)
    ws.row_dimensions[sig_row_num].height = sig_height

    sig_align = Alignment(horizontal="center", vertical="bottom")
    for s_item in sig_info.get("items", []):
        merge_cols = s_item["merge_cols"]
        col_start, col_end = merge_cols.split(":")
        sig_range = f"{col_start}{sig_row_num}:{col_end}{sig_row_num}"
        ws.merge_cells(sig_range)
        top_left_cell = ws.cell(row=sig_row_num, column=openpyxl.utils.column_index_from_string(col_start))
        top_left_cell.value = s_item["label"]
        top_left_cell.font = f_sig
        top_left_cell.alignment = sig_align
        # Notice: signature row explicitly has no borders per instructions

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
