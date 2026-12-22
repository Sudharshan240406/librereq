# LibreReq Phase 2 — Student Learning Notes

Welcome to **Phase 2 of LibreReq**! In Phase 1, we built the syllabus extraction engine that parses course headers and book lists from VTU PDFs. In Phase 2, we turn those extracted books into the official **KSIT Books Indent Form** in both Excel (`.xlsx`) and PDF formats, store records in a SQLite database, and provide direct download endpoints.

---

## 1. What Was Built in Phase 2

1. **Template-Driven Engine (`ksit_books_indent.json`)**:
   - Layout, fonts, headers, column widths, banners, and signature boxes are completely decoupled from code into a declarative JSON specification.
   - Changing the template format requires editing only the JSON file, not Python code.

2. **Excel Indent Generator (`openpyxl`)**:
   - Generates official KSIT landscape A4 spreadsheets.
   - Formats title block (rows 1-3), department line (row 4), department/library banners (row 5), two-row merged table headers (rows 6-7), wrapped & centered data rows (rows 8+), and signature blocks (HOD, Chief Librarian, Principal).
   - Strict column rules:
     - **Col A**: Continuous Sl. No. (1..N across all courses in syllabus order).
     - **Col B**: Book Title.
     - **Col C**: Author(s).
     - **Col D**: Publisher, Edition, Year (non-empty fields joined by commas, never guessed).
     - **Col E**: Type (`Text book` or `Reference`).
     - **Col F**: Semester & Class Strength (e.g. `V Sem (180)`).
     - **Col G**: Copies Requested (empty by default).
     - **Cols H–K**: Library columns (empty by default).
     - Inside each course: Textbooks are placed before reference books.

3. **Dual PDF Generator**:
   - **Primary**: Headless LibreOffice (`soffice`) for pixel-perfect Excel-to-PDF conversion.
   - **Fallback**: ReportLab engine that renders the same landscape tabular structure, fonts, alignments, and banners directly from the template and data.

4. **SQLite Database (via SQLAlchemy)**:
   - Stores processed syllabi, courses, books, and export records persistently.
   - Tables: `syllabi`, `courses`, `books`, `exports`.

5. **REST API Endpoints**:
   - `POST /api/process`: Uploads a syllabus PDF, extracts data, saves to database, generates Excel + PDF, and returns download URLs.
   - `GET /api/download/{syllabus_id}/xlsx`: Downloads the generated Excel workbook.
   - `GET /api/download/{syllabus_id}/pdf`: Downloads the generated PDF document.
   - `GET /api/extract` & `GET /health`: Maintained from Phase 1.

---

## 2. Role of Each File

```
librereq/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI application setup, lifecycle, routes & error handlers
│   │   ├── config.py                   # Global settings (CLASS_STRENGTH, storage & DB paths)
│   │   ├── schemas.py                  # Pydantic models (Book, Course, ProcessResponse, ErrorResponse)
│   │   ├── db/
│   │   │   ├── models.py               # SQLAlchemy models (SyllabusModel, CourseModel, BookModel, ExportModel)
│   │   │   └── session.py              # SQLite engine, session maker, init_db()
│   │   ├── routers/
│   │   │   ├── extract.py              # POST /api/extract (JSON only)
│   │   │   ├── process.py              # POST /api/process (Full pipeline: DB + Excel + PDF)
│   │   │   └── download.py             # GET /api/download/{syllabus_id}/{xlsx|pdf}
│   │   └── services/
│   │       ├── pdf_reader.py           # pdfplumber with PyMuPDF fallback & scanned PDF detection
│   │       ├── course_splitter.py      # Segments syllabus into individual courses & course codes
│   │       ├── book_parser.py          # Rule-based book field extraction & safety checks
│   │       ├── semester.py             # Roman numeral normalization & digit cross-checks
│   │       ├── template_engine.py      # Loads JSON templates & formats rows strictly to column rules
│   │       ├── excel_generator.py      # openpyxl workbook builder from template
│   │       └── pdf_generator.py        # LibreOffice headless converter + ReportLab fallback
│   ├── templates/
│   │   └── ksit_books_indent.json      # Declarative KSIT Books Indent form structure
│   ├── storage/                        # Generated .xlsx, .pdf, and SQLite database
│   ├── samples/
│   │   └── 3csesyll.pdf                # Reference sample VTU syllabus
│   └── tests/
│       ├── golden_3csesyll.json        # 39 expected books benchmark
│       ├── test_extract.py             # Phase 1 extraction unit tests
│       ├── test_phase2.py              # Phase 2 processing, Excel, PDF & DB tests
│       └── test_services.py            # Services unit tests
└── docs/
    ├── PHASE1_NOTES.md
    └── PHASE2_NOTES.md
```

---

## 3. How a Request Flows Through the System

```
User (Browser / Swagger / HTTP Client)
       │
       │ POST /api/process (multipart PDF upload)
       ▼
app/routers/process.py
       │
       ├──► 1. File Validation (extension, size, empty check)
       ├──► 2. pdf_reader.read_pdf() (extract text, fallback to PyMuPDF if needed)
       ├──► 3. course_splitter.split_courses() (identify course boundaries)
       ├──► 4. book_parser.extract_books_for_course() (extract titles, authors, publishers)
       │
       ├──► 5. Database Storage (SQLite via SQLAlchemy)
       │       Insert: syllabi ──► courses ──► books
       │
       ├──► 6. template_engine.prepare_indent_rows()
       │       - Sort textbooks first, then references
       │       - Assign continuous Sl No (1..N)
       │       - Format: Publisher, Edition, Year
       │       - Format: V Sem (180)
       │
       ├──► 7. excel_generator.generate_books_indent_xlsx()
       │       Reads ksit_books_indent.json ──► builds styled .xlsx in backend/storage/
       │
       ├──► 8. pdf_generator.generate_pdf()
       │       Tries LibreOffice headless ──► Fallback: ReportLab PDF
       │
       ├──► 9. Record exports in DB (ExportModel)
       │
       ▼
JSON Response:
{
  "syllabus_id": "...",
  "semester": "V",
  "course_count": 9,
  "book_count": 39,
  "warnings": [...],
  "pdf_method": "reportlab",
  "downloads": {
    "xlsx": "/api/download/{id}/xlsx",
    "pdf": "/api/download/{id}/pdf"
  }
}
```

---

## 4. How the Template Engine Drives the Sheet

Instead of hardcoding row numbers, column widths, and fonts inside Python functions, `backend/templates/ksit_books_indent.json` describes the document layout:

1. **Page Setup**: `orientation`: `"landscape"`, `margins`, and `print_title_rows`: `"6:7"`.
2. **Fonts**: Names (`Times New Roman`), sizes, bold/normal for titles, banners, headers, and data cells.
3. **Title Rows & Department Line**: Merged ranges (`A1:K1`, `A2:K2`, `A3:K3`, `A4:E4`) and text strings.
4. **Header Merges**: Specifies vertical merges `A6:A7`..`G6:G7`, `H6:I7`, `J6:K6`, and subheaders `J7`, `K7`.
5. **Column Definitions**: Column letters, field keys, and display widths.
6. **Signatures**: Dynamic row placement (`offset_from_last_data`: 1) with merged labels for `HOD`, `Chief Librarian`, and `Principal`.

---

## 5. How Excel and PDF Are Generated

### Excel Generation (`openpyxl`)
- `excel_generator.py` initializes a blank workbook.
- It writes headers and applies borders cell by cell across merged ranges.
- Data rows start dynamically at row 8. Row heights are automatically calculated from text length to prevent text clipping when printed.
- The signature block is placed immediately after the last data row with tall row height (50pt) to allow signing room.

### PDF Generation
- **Primary Method**: If LibreOffice (`soffice`) is installed, it runs `soffice --headless --convert-to pdf` on the `.xlsx` file. This produces a faithful match of Excel's print view.
- **ReportLab Fallback**: If LibreOffice is not installed, ReportLab builds an A4 landscape table document using the exact cell spans, fonts, and text wraps from the template JSON. The response indicates `pdf_method: "reportlab"`.

---

## 6. What the SQLite Database Stores

The SQLite database file is stored at `backend/storage/librereq.db`:

- **`syllabi`**: Tracks each uploaded syllabus (`id`, original `filename`, `semester`, `status`, `created_at`).
- **`courses`**: Extracted courses linked to a syllabus (`id`, `syllabus_id`, `course_code`, `course_title`, `semester`).
- **`books`**: Extracted books (`id`, `syllabus_id`, `course_id`, `title`, `authors`, `publisher`, `edition`, `year`, `type`, `order_index`).
- **`exports`**: Saved export files (`id`, `syllabus_id`, `format`, `path`, `created_at`).

---

## 7. How to Run and Test

### 1. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 2. Start the Server
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend
```

### 3. Open Swagger UI
Open [http://localhost:8000/docs](http://localhost:8000/docs) in your browser:
- Try `POST /api/process` with `backend/samples/3csesyll.pdf`.
- Use the returned download URLs to inspect the generated `.xlsx` and `.pdf` files.

### 4. Run the Pytest Suite
```bash
python -m pytest backend/tests -v
```
All 21 unit and integration tests will execute and pass.

---

## 8. Known Limitations

1. **LibreOffice Requirement for Identical Excel PDF Rendering**: When LibreOffice is absent, ReportLab provides an accurate fallback, but minor font metric differences exist between Word/Excel rendering engines and ReportLab canvas drawing.
2. **Scanned / Image-Only PDFs**: Image PDFs without an OCR text layer cannot be parsed; the API returns `SCANNED_PDF_NOT_SUPPORTED`.
3. **Copies Requested Rule Pending**: Column G is currently left empty (`None`) pending institutional policy on textbook vs. reference copies calculation.

### Subsequent Layout & Peer Verification Updates
- **A4 Landscape & Split-Prevention (`e8a85e4`, `82fd328`, `05c1d28`)**: Configured A4 paper size (`9`) in `ksit_books_indent.json`, installed `fonts-crosextra-carlito` in Docker for Calibri-metric fidelity, and added a `fit_width` safety net (`pdf_layout` field in `/api/process`) so all 11 columns stay on one page width without horizontal clipping.
- **Peer Verification Workflow (`docs/verification/`)**: Generated per-PDF extraction reports across all 10 unique syllabus PDFs (`docs/verification/SUMMARY.md`, updated in `eeda75e`) for manual human sign-off (`Verified by: <name> (<date>)`), with verified PRs merged for 7th sem (PR #1 `cee4e41`, `docs/verification/7th sem syllabus.md`) and 6th sem (PR #2 `1b38e19`, `docs/verification/6th sem syllabus.md`).

---

## 9. Check Your Understanding

1. **Why is the template stored in JSON rather than Python code?**
   *Answer*: To follow the Open-Closed Principle. If the college changes the form format, margins, or title lines, we can update or swap the JSON template without modifying or breaking any application code.

2. **Why does each course order textbooks before reference books in the Indent?**
   *Answer*: KSIT library procurement prioritizes mandatory textbooks over supplementary reference titles. Grouping textbooks first allows library staff to quickly total core textbook requisitions.

3. **How does the system know whether to use LibreOffice or ReportLab for PDF generation?**
   *Answer*: The system inspects `PATH` and standard system installation directories for `soffice.exe`. If found, it attempts headless conversion; if missing or if the command fails, it gracefully falls back to ReportLab.

4. **Why are generated filenames on disk (e.g. `Books_Indent_{uuid}.xlsx`) different from download filenames (e.g. `Books_Indent_V_Sem.xlsx`)?**
   *Answer*: Storage files use unique UUIDs to prevent file overwrites and path traversal attacks. When served to users, `Content-Disposition` provides a readable name.

5. **Why does openpyxl store `ws.print_title_rows` as `"$6:$7"` even if assigned `"6:7"`?**
   *Answer*: Excel formulas and print titles require absolute row references (`$`), so openpyxl automatically normalizes range coordinates to Excel's internal absolute reference syntax.
