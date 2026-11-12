import sys
import os
import shutil
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app

def run_pipeline():
    sample_pdf = backend_dir / "samples" / "3csesyll.pdf"
    check_dir = backend_dir / "storage" / "check"
    check_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading sample syllabus: {sample_pdf}")
    client = TestClient(app)

    with open(sample_pdf, "rb") as f:
        res = client.post("/api/process", files={"file": ("3csesyll.pdf", f, "application/pdf")})

    if res.status_code != 200:
        print(f"Error {res.status_code}: {res.text}")
        sys.exit(1)

    data = res.json()
    print("Process API response:")
    print(f"  syllabus_id: {data.get('syllabus_id')}")
    print(f"  semester: {data.get('semester')}")
    print(f"  course_count: {data.get('course_count')}")
    print(f"  book_count: {data.get('book_count')}")
    print(f"  pdf_method: {data.get('pdf_method')}")
    print(f"  warnings: {len(data.get('warnings', []))} warning(s)")
    for w in data.get('warnings', []):
        print(f"    - {w}")

    downloads = data.get("downloads", {})
    xlsx_url = downloads.get("xlsx")
    pdf_url = downloads.get("pdf")
    print(f"  Download URLs: xlsx={xlsx_url}, pdf={pdf_url}")

    # Download XLSX
    res_xlsx = client.get(xlsx_url)
    assert res_xlsx.status_code == 200, f"Failed to download xlsx: {res_xlsx.status_code}"
    target_xlsx = check_dir / "Books_Indent_generated.xlsx"
    with open(target_xlsx, "wb") as f:
        f.write(res_xlsx.content)
    print(f"Downloaded XLSX to {target_xlsx} ({len(res_xlsx.content)} bytes)")

    # Download PDF
    res_pdf = client.get(pdf_url)
    assert res_pdf.status_code == 200, f"Failed to download pdf: {res_pdf.status_code}"
    target_pdf = check_dir / "Books_Indent_generated.pdf"
    with open(target_pdf, "wb") as f:
        f.write(res_pdf.content)
    print(f"Downloaded PDF to {target_pdf} ({len(res_pdf.content)} bytes)")

    return target_xlsx, target_pdf

if __name__ == "__main__":
    run_pipeline()
