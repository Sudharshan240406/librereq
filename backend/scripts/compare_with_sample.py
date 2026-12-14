"""Compare a generated Books Indent .xlsx with the official KSIT sample form.

Usage:  python compare_with_sample.py <official_sample.xlsx> <generated.xlsx>
Checks the fixed top part (rows 1-7), column widths, page setup, the look of the
first data row, and the signature row. Data rows are not compared (the number of
books differs). Prints PASS or a list of differences.
"""
import sys
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter, range_boundaries

def norm(v): return " ".join(str(v).split()) if v is not None else ""
def side(b): return tuple((getattr(b, s).style if getattr(b, s) else None) for s in ("left", "right", "top", "bottom"))
def look(c):
    return {"font": (c.font.name, c.font.sz, bool(c.font.b)), "align": (c.alignment.horizontal, c.alignment.vertical, bool(c.alignment.wrap_text)), "border": side(c.border)}
def merges_in(ws, r1, r2):
    out = set()
    for m in ws.merged_cells.ranges:
        c1, a, c2, b = range_boundaries(str(m))
        if a >= r1 and b <= r2: out.add(str(m))
    return out
def find_sig(ws):
    for r in range(8, ws.max_row + 1):
        for c in range(1, 12):
            if norm(ws.cell(r, c).value).upper() == "HOD": return r
    return None

def main(sample_path, gen_path):
    a = load_workbook(sample_path).worksheets[0]
    b = load_workbook(gen_path).worksheets[0]
    diffs = []
    # 1. rows 1-7: text, look, merges, heights
    for r in range(1, 8):
        for c in range(1, 12):
            ca, cb = a.cell(r, c), b.cell(r, c)
            pos = f"{get_column_letter(c)}{r}"
            if norm(ca.value) != norm(cb.value): diffs.append(f"{pos} text: sample={norm(ca.value)!r} generated={norm(cb.value)!r}")
            if ca.value is not None or cb.value is not None:
                if look(ca) != look(cb): diffs.append(f"{pos} look: sample={look(ca)} generated={look(cb)}")
            elif side(ca.border) != side(cb.border): diffs.append(f"{pos} border: sample={side(ca.border)} generated={side(cb.border)}")
        ha, hb = a.row_dimensions[r].height, b.row_dimensions[r].height
        if (ha or 0) and abs((ha or 0) - (hb or 0)) > 2: diffs.append(f"row {r} height: sample={ha} generated={hb}")
    ma, mb = merges_in(a, 1, 7), merges_in(b, 1, 7)
    for m in sorted(ma - mb): diffs.append(f"merge missing in generated: {m}")
    for m in sorted(mb - ma): diffs.append(f"extra merge in generated: {m}")
    # 2. column widths
    for c in range(1, 12):
        L = get_column_letter(c); wa, wb = a.column_dimensions[L].width, b.column_dimensions[L].width
        if wa is None or wb is None or abs(wa - wb) > 0.6: diffs.append(f"column {L} width: sample={wa} generated={wb}")
    # 3. page setup
    pa, pb = a.page_setup, b.page_setup
    if pa.orientation != pb.orientation: diffs.append(f"orientation: sample={pa.orientation} generated={pb.orientation}")
    if pa.paperSize != pb.paperSize:
        if pa.paperSize is None and pb.paperSize == 9:
            print("ACCEPTED DIFFERENCE: paper size sample=None generated=9 (A4; official form has no paper size set, required for Linux LibreOffice A4 PDF export)")
        else:
            diffs.append(f"paper size: sample={pa.paperSize} generated={pb.paperSize}")
    for k in ("left", "right", "top", "bottom"):
        x, y = getattr(a.page_margins, k), getattr(b.page_margins, k)
        if abs(x - y) > 0.02: diffs.append(f"margin {k}: sample={x} generated={y}")
    if (pa.scale or 100) != (pb.scale or 100): diffs.append(f"print scale: sample={pa.scale} generated={pb.scale}")
    fa = bool(a.sheet_properties.pageSetUpPr and a.sheet_properties.pageSetUpPr.fitToPage)
    fb = bool(b.sheet_properties.pageSetUpPr and b.sheet_properties.pageSetUpPr.fitToPage)
    if fa != fb: diffs.append(f"fit-to-page: sample={fa} generated={fb}")
    elif fa and (pa.fitToWidth, pa.fitToHeight) != (pb.fitToWidth, pb.fitToHeight): diffs.append(f"fit-to-page size: sample={(pa.fitToWidth, pa.fitToHeight)} generated={(pb.fitToWidth, pb.fitToHeight)}")
    if str(a.print_title_rows) != str(b.print_title_rows): diffs.append(f"print title rows: sample={a.print_title_rows} generated={b.print_title_rows}")
    # 4. first data row look (row 8)
    for c in range(1, 12):
        if look(a.cell(8, c)) != look(b.cell(8, c)): diffs.append(f"{get_column_letter(c)}8 look: sample={look(a.cell(8, c))} generated={look(b.cell(8, c))}")
    # 5. signature row
    sa, sb = find_sig(a), find_sig(b)
    if sb is None: diffs.append("generated file has no signature row (no 'HOD' label found)")
    else:
        for c in range(1, 12):
            if norm(a.cell(sa, c).value) != norm(b.cell(sb, c).value): diffs.append(f"signature {get_column_letter(c)}: sample={norm(a.cell(sa, c).value)!r} generated={norm(b.cell(sb, c).value)!r}")
        ra = {str(m).replace(str(sa), "#") for m in a.merged_cells.ranges if m.min_row == sa}
        rb = {str(m).replace(str(sb), "#") for m in b.merged_cells.ranges if m.min_row == sb}
        if ra != rb: diffs.append(f"signature merges: sample={sorted(ra)} generated={sorted(rb)}")
        if any(side(b.cell(sb, c).border) != (None,) * 4 for c in range(1, 12)): diffs.append("signature row should have no borders")
    # 6. data rows summary
    nb = (sb - 8) if sb else 0
    print(f"Generated data rows: {nb}  (sample has {sa - 8 if sa else '?'}; the count differs by design)")
    if sa and sb:
        ha = [a.row_dimensions[r].height or 15 for r in range(8, sa)]
        hb = [b.row_dimensions[r].height or 15 for r in range(8, sb)]
        print(f"Data row height (points): sample avg={sum(ha)/len(ha):.0f} max={max(ha):.0f} | generated avg={sum(hb)/len(hb):.0f} max={max(hb):.0f}")
        if sum(hb)/len(hb) > 1.4 * sum(ha)/len(ha): diffs.append("data rows are much taller than the sample (the PDF will have too many pages)")
    print(f"Merged ranges rows 1-7: sample={len(ma)} generated={len(mb)}")
    if diffs:
        print(f"\nDIFFERENCES FOUND ({len(diffs)}):")
        for d in diffs: print(" -", d)
        sys.exit(1)
    print("\nPASS: the fixed part of the form matches the official sample.")

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
