import os
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app

SAMPLES_MORE_DIR = backend_dir / "samples" / "more"


def run_batch_check(samples_dir: Path = SAMPLES_MORE_DIR):
    """
    Runs every PDF in samples_dir through /api/process and prints a structured verification table.
    Guaranteed never to crash on corrupted or non-syllabus PDFs.
    """
    if not samples_dir.exists():
        print(f"Directory {samples_dir} does not exist.")
        return

    pdf_files = sorted(list(samples_dir.glob("*.pdf")))
    if not pdf_files:
        print(f"No .pdf files found in {samples_dir}. Drop VTU syllabus PDFs there to batch verify.")
        return

    client = TestClient(app)
    results = []

    print(f"\n=========================================================================================")
    print(f" LibreReq Batch Syllabus Verification — Scanning: {samples_dir}")
    print(f" Found {len(pdf_files)} PDF file(s)")
    print(f"=========================================================================================\n")

    for pdf_path in pdf_files:
        filename = pdf_path.name
        try:
            with open(pdf_path, "rb") as f:
                content = f.read()

            response = client.post(
                "/api/process",
                files={"file": (filename, content, "application/pdf")}
            )

            if response.status_code == 200:
                data = response.json()
                semester = str(data.get("semester", "—"))
                courses = str(data.get("course_count", 0))
                books = str(data.get("book_count", 0))
                warnings_list = data.get("warnings", [])
                warnings = f"{len(warnings_list)} warning(s)" if warnings_list else "None"
                status_str = "OK"
                pdf_method = data.get("pdf_method", "—")
            else:
                data = response.json()
                semester = "—"
                courses = "—"
                books = "—"
                warnings = "—"
                status_str = data.get("error_code", f"HTTP_{response.status_code}")
                pdf_method = "—"

        except Exception as exc:
            semester = "—"
            courses = "—"
            books = "—"
            warnings = "—"
            status_str = f"ERROR: {str(exc)[:20]}"
            pdf_method = "—"

        results.append({
            "file": filename,
            "semester": semester,
            "courses": courses,
            "books": books,
            "warnings": warnings,
            "status": status_str,
            "pdf_method": pdf_method
        })

    # Print formatted table
    col_widths = {
        "file": max(24, max(len(r["file"]) for r in results)),
        "semester": 10,
        "courses": 9,
        "books": 7,
        "warnings": 16,
        "status": 22,
        "pdf_method": 12
    }

    header = (
        f"{'File':<{col_widths['file']}} | "
        f"{'Semester':<{col_widths['semester']}} | "
        f"{'Courses':<{col_widths['courses']}} | "
        f"{'Books':<{col_widths['books']}} | "
        f"{'Warnings':<{col_widths['warnings']}} | "
        f"{'Status / Code':<{col_widths['status']}} | "
        f"{'PDF Method':<{col_widths['pdf_method']}}"
    )
    separator = "-" * len(header)

    print(header)
    print(separator)
    for r in results:
        print(
            f"{r['file']:<{col_widths['file']}} | "
            f"{r['semester']:<{col_widths['semester']}} | "
            f"{r['courses']:<{col_widths['courses']}} | "
            f"{r['books']:<{col_widths['books']}} | "
            f"{r['warnings']:<{col_widths['warnings']}} | "
            f"{r['status']:<{col_widths['status']}} | "
            f"{r['pdf_method']:<{col_widths['pdf_method']}}"
        )
    print(separator)
    print(f"\nBatch processing finished successfully: {len(results)} file(s) evaluated.\n")


if __name__ == "__main__":
    run_batch_check()
