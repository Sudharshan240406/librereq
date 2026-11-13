import math
from pathlib import Path
from typing import List, Dict, Any, Optional

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.services.template_engine import IndentTemplate


def _get_font(font_def: Dict[str, Any]) -> Font:
    return Font(
        name=font_def.get("name", "Times New Roman"),
        size=font_def.get("size", 12.0),
        bold=font_def.get("bold", False),
        italic=font_def.get("italic", False)
    )


def _thin_border() -> Border:
    thin = Side(border_style="thin", color="000000")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _apply_banner_borders(ws):
    """Applies exact banner borders matching the official sample form."""
    thin = Side(border_style="thin", color="000000")
    # A5:G5
    ws["A5"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col in ["B", "C", "D", "E", "F"]:
        ws[f"{col}5"].border = Border(top=thin, bottom=thin)
    ws["G5"].border = Border(right=thin, top=thin, bottom=thin)

    # H5:K5
    ws["H5"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col in ["I", "J"]:
        ws[f"{col}5"].border = Border(top=thin, bottom=thin)
    ws["K5"].border = Border(right=thin, top=thin, bottom=thin)


def _apply_header_borders(ws):
    """Applies exact header borders for rows 6 and 7 matching the official sample form."""
    thin = Side(border_style="thin", color="000000")
    # Columns A through G (1..7)
    for c in range(1, 8):
        L = get_column_letter(c)
        ws[f"{L}6"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
        ws[f"{L}7"].border = Border(left=thin, right=thin, top=None, bottom=thin)

    # H6:I7 block
    ws["H6"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws["I6"].border = Border(left=None, right=thin, top=thin, bottom=None)
    ws["H7"].border = Border(left=thin, right=None, top=None, bottom=thin)
    ws["I7"].border = Border(left=None, right=thin, top=None, bottom=thin)

    # J6:K6
    ws["J6"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws["K6"].border = Border(left=None, right=thin, top=thin, bottom=thin)

    # J7 and K7
    ws["J7"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws["K7"].border = Border(left=thin, right=thin, top=thin, bottom=thin)


def _calculate_row_height(row_data: Dict[str, Any], col_widths: Dict[str, float]) -> float:
    """Estimates row height matching the official KSIT sample form (48 to 74.25 points)."""
    max_lines = 1
    for key, text in row_data.items():
        if not text or not isinstance(text, str):
            continue
        w = 20.0
        if key == "title":
            w = col_widths.get("B", 29.4)
        elif key == "authors":
            w = col_widths.get("C", 18.8)
        elif key == "pub_ed_year":
            w = col_widths.get("D", 20.8)

        chars_per_line = max(10, int(w * 0.92))
        lines = 0
        for segment in text.split("\n"):
            lines += max(1, math.ceil(len(segment) / chars_per_line))
        if lines > max_lines:
            max_lines = lines

    if max_lines <= 1:
        return 48.0
    elif max_lines == 2:
        return 56.25
    elif max_lines == 3:
        return 65.25
    else:
        return 74.25


def generate_books_indent_xlsx(
    template: IndentTemplate,
    rows: List[Dict[str, Any]],
    output_path: Path,
    department_name: Optional[str] = None,
    break_before_last_rows: int = 0
) -> Path:
    """
    Generates the official KSIT Books Indent Excel spreadsheet from template and row data.
    Strictly follows the template JSON specification and KSIT form rules.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"

    # 1. Page Setup
    ps = template.page_setup
    ws.page_setup.orientation = ps.get("orientation", "landscape")
    paper_sz = ps.get("paper_size")
    if paper_sz is not None:
        ws.page_setup.paperSize = paper_sz
    scale = ps.get("scale")
    if scale is not None:
        ws.page_setup.scale = scale

    ws.print_title_rows = ps.get("print_title_rows", "$6:$7")

    margins = ps.get("margins", {})
    ws.page_margins.left = margins.get("left", 0.29)
    ws.page_margins.right = margins.get("right", 0.15)
    ws.page_margins.top = margins.get("top", 0.45)
    ws.page_margins.bottom = margins.get("bottom", 0.39)
    ws.page_margins.header = margins.get("header", 0.3)
    ws.page_margins.footer = margins.get("footer", 0.3)

    # 2. Fonts from template
    fonts = template.fonts
    f_title = _get_font(fonts.get("title", {"name": "Times New Roman", "size": 14.0, "bold": True}))
    f_dept = _get_font(fonts.get("department", {"name": "Times New Roman", "size": 14.0, "bold": True}))
    f_banner = _get_font(fonts.get("banner", {"name": "Times New Roman", "size": 14.0, "bold": True}))
    f_header = _get_font(fonts.get("header", {"name": "Times New Roman", "size": 12.0, "bold": False}))
    f_header_k = _get_font(fonts.get("header_k", {"name": "Times New Roman", "size": 11.0, "bold": False}))
    f_data = _get_font(fonts.get("data", {"name": "Times New Roman", "size": 12.0, "bold": False}))
    f_data_k = _get_font(fonts.get("data_k", {"name": "Times New Roman", "size": 11.0, "bold": False}))
    f_sig = _get_font(fonts.get("signature", {"name": "Times New Roman", "size": 14.0, "bold": True}))

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    # Column widths
    col_widths = {c["col"]: float(c.get("width", 15)) for c in template.columns}
    for col_def in template.columns:
        if col_def.get("skip_dimension"):
            continue
        col_letter = col_def["col"]
        cd = ws.column_dimensions[col_letter]
        cd.width = float(col_def.get("width", 15))
        if "min_col" in col_def:
            cd.min = int(col_def["min_col"])
        if "max_col" in col_def:
            cd.max = int(col_def["max_col"])

    # Row heights from template
    row_heights = template.data.get("row_heights", {})
    for r in range(1, 8):
        if str(r) in row_heights:
            ws.row_dimensions[r].height = float(row_heights[str(r)])

    # 3. Rows 1-3: Title Block (merged A:K, centered, Times New Roman 14 bold)
    for t_item in template.title_rows:
        r_num = t_item["row"]
        merge_range = t_item["merge"]
        ws.merge_cells(merge_range)
        top_cell = ws.cell(row=r_num, column=1, value=t_item["text"])
        top_cell.font = f_title
        top_cell.alignment = center_align

    # 4. Row 4: Department Line (merged A4:E4, left aligned, bottom border on A..E only)
    dept_info = template.department_line
    d_row = dept_info.get("row", 4)
    d_merge = dept_info.get("merge", "A4:E4")
    dept_text_template = dept_info.get("text", "Department : {department_name}")
    dept_val = department_name or dept_info.get("default_department", "Computer Science and Engineering ( UG)")
    dept_full_text = dept_text_template.format(department_name=dept_val)

    ws.merge_cells(d_merge)
    d_cell = ws.cell(row=d_row, column=1, value=dept_full_text)
    d_cell.font = f_dept
    d_cell.alignment = left_align

    # Bottom border on row 4 only for columns A through E
    bottom_side = Side(border_style="thin", color="000000")
    for col_idx in range(1, 6):
        ws.cell(row=d_row, column=col_idx).border = Border(bottom=bottom_side)

    # 5. Row 5: Banners (A5:G5 'To be filled by the Department', H5:K5 'To be filled by the Library')
    for b_item in template.banners:
        b_range = b_item["range"]
        ws.merge_cells(b_range)
        top_left = b_range.split(":")[0]
        cell = ws[top_left]
        cell.value = b_item["text"]
        cell.font = f_banner
        cell.alignment = center_align

    _apply_banner_borders(ws)

    # 6. Rows 6-7: Header Rows
    h_info = template.header_rows
    for c_item in h_info.get("cells", []):
        c_font = f_header_k if c_item.get("font") == "header_k" else f_header
        if "merge" in c_item:
            m_range = c_item["merge"]
            ws.merge_cells(m_range)
            top_left = m_range.split(":")[0]
            cell = ws[top_left]
            cell.value = c_item["text"]
            cell.font = c_font
            cell.alignment = center_align
        elif "cell" in c_item:
            c_coord = c_item["cell"]
            cell = ws[c_coord]
            cell.value = c_item["text"]
            cell.font = c_font
            cell.alignment = center_align

    _apply_header_borders(ws)

    # 7. Data rows from row 8
    start_row = template.data_start_row
    col_keys = [c["key"] for c in template.columns]
    thin_border = _thin_border()

    current_row = start_row
    for r_data in rows:
        ws.row_dimensions[current_row].height = _calculate_row_height(r_data, col_widths)
        for col_idx, key in enumerate(col_keys, start=1):
            val = r_data.get(key, "")
            cell = ws.cell(row=current_row, column=col_idx, value=val if val != "" else None)
            # Column K uses 11.0 font per official sample
            cell.font = f_data_k if col_idx == 11 else f_data
            cell.alignment = center_align
            cell.border = thin_border
        current_row += 1

    # 8. Signature row after the last data row (no borders, tall row for signing)
    last_data_row = current_row - 1
    sig_info = template.signature_row
    offset = sig_info.get("offset_from_last_data", 1)
    sig_row_num = last_data_row + offset
    sig_height = sig_info.get("row_height", 69.0)
    ws.row_dimensions[sig_row_num].height = sig_height

    for s_item in sig_info.get("items", []):
        merge_cols = s_item["merge_cols"]
        col_start, col_end = merge_cols.split(":")
        sig_range = f"{col_start}{sig_row_num}:{col_end}{sig_row_num}"
        ws.merge_cells(sig_range)
        top_left_cell = ws.cell(row=sig_row_num, column=openpyxl.utils.column_index_from_string(col_start))
        top_left_cell.value = s_item["label"]
        top_left_cell.font = f_sig
        h_align = s_item.get("align", "center")
        top_left_cell.alignment = Alignment(horizontal=h_align, vertical=None, wrap_text=True)

    # Ensure signature row has no borders
    for c in range(1, 12):
        ws.cell(row=sig_row_num, column=c).border = Border()

    # 9. Optional manual row break before the last k data rows to ensure the signature row
    # shares the last page with at least k data rows in PDF export
    if break_before_last_rows > 0 and len(rows) >= break_before_last_rows:
        data_end_row = 7 + len(rows)
        break_row_id = data_end_row - break_before_last_rows
        from openpyxl.worksheet.pagebreak import Break
        ws.row_breaks.append(Break(id=break_row_id))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
