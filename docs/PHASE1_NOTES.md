# Phase 1: LibreReq Syllabus Extraction System — Student Learning Guide

Welcome to **LibreReq**! This project was built for KSIT (a VTU-affiliated engineering college in Bengaluru) to automate the textbook and reference book indent process.

In the past, college professors had to manually read through 30+ pages of VTU syllabus PDFs, copy textbook names, author names, publishers, and edition details one-by-one into an Excel sheet. That process was slow, tedious, and prone to human typos.

**Phase 1** creates the core extraction engine: a FastAPI web service that accepts a syllabus PDF and extracts all courses, textbooks, and reference books accurately using a rule-based algorithm.

---

## 1. What Was Built in Phase 1

1. **A Modular Backend Architecture**: Clean separation of concerns across configurations, data schemas, API routes, and specialized services.
2. **Rule-Based Extraction Engine**: A 4-stage pipeline that parses complex, multi-page, non-standard VTU syllabi without relying on expensive, slow, or hallucinating LLMs.
3. **Strict Data Contracts**: Pydantic v2 data models guaranteeing exact JSON schemas for output and error responses.
4. **Resilient Error Handling**: Graceful, structured error responses for corrupt files, empty uploads, wrong file extensions, oversized files, or unreadable PDFs.
5. **Automated Test Suite**: Pytest test suite asserting exact course counts, textbook counts, reference book counts, and exact author/publisher/edition records.

---

## 2. Directory Structure and Role of Each File

```text
librereq/
├── backend/
│   ├── app/
│   │   ├── __init__.py           # Marks app as a Python package
│   │   ├── main.py               # FastAPI entry point, CORS, health endpoint, exception handlers
│   │   ├── config.py             # Centralized settings (CLASS_STRENGTH = 180, MAX_UPLOAD_MB = 20)
│   │   ├── schemas.py            # Pydantic v2 models (Book, Course, SyllabusExtractResponse, ErrorResponse)
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   └── extract.py        # POST /api/extract multipart upload endpoint & validation
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── pdf_reader.py     # PDF text extraction (pdfplumber with PyMuPDF fallback)
│   │       ├── course_splitter.py# Splits multi-page PDF into individual course units
│   │       ├── book_parser.py    # Extracts & splits book records into title/author/publisher/edition/year
│   │       └── semester.py       # Roman numeral conversion & course code cross-checking
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_extract.py       # API integration tests & bad-input assertion tests
│   │   └── test_services.py      # Unit tests for semester and book parsing logic
│   ├── samples/
│   │   └── 3csesyll.pdf          # Real VTU 5th Sem CSE Syllabus PDF
│   └── requirements.txt          # Python dependencies
├── docs/
│   └── PHASE1_NOTES.md           # This educational guide
├── README.md                     # Quickstart, setup instructions, and API docs
└── .gitignore                    # Prevents caches, virtual environments, and binaries from git
```

### File-by-File Breakdown

- **`config.py`**: Keeps configurable parameters in one place (e.g. KSIT default class strength `180`, max upload size `20 MB`).
- **`schemas.py`**: Defines the data models. If any service attempts to produce invalid data, Pydantic immediately catches it.
- **`pdf_reader.py`**: Handles low-level PDF bytes reading. Opens the PDF using `pdfplumber` to extract text and tables. If a page has overlapping text or formatting quirks, it automatically falls back to `pymupdf` (`fitz`).
- **`course_splitter.py`**: Scans the text layer for course header tables (e.g., `Course Code BCS501`, `Semester V`). It groups pages corresponding to each course and resolves anomalies like overlapping character layers (`BCS515A` vs `BAI515A`).
- **`book_parser.py`**: The heart of the extraction logic. It scans the "Suggested Learning Resources" box at the end of each course, ignores module-level chapter mentions (like `Textbook 1: Chapter 5`), rejoins broken lines and multi-page splits, removes running page headers/footers, and parses fields (authors, title, publisher, edition, year, type).
- **`semester.py`**: Converts digits and Roman numerals (`5` -> `V`), extracts the semester digit from course codes (e.g., `BCS501` -> `5`), and cross-checks them to generate warnings on mismatch.
- **`extract.py`**: The API controller. Validates the incoming HTTP multipart upload, coordinates the services, and returns the final JSON response.
- **`main.py`**: Boots the FastAPI server, exposes `/health`, and registers global exception handlers ensuring no raw 500 stack traces reach the client.

---

## 3. How a Request Flows Through the System

Here is a step-by-step trace of what happens when a user uploads `3csesyll.pdf`:

```text
+-------------------------------------------------------------------------------+
| User / Client uploads PDF via HTTP POST to /api/extract                       |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 1. Router (routers/extract.py):                                               |
|    - Checks file extension (.pdf)                                             |
|    - Reads bytes & checks for empty file (0 bytes) or oversized file (>20 MB) |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 2. PDF Reader Service (services/pdf_reader.py):                               |
|    - Opens stream with pdfplumber                                             |
|    - If password-protected or corrupt -> returns ErrorResponse (422)          |
|    - Fallback to PyMuPDF if text extraction returns empty                     |
|    - Produces List[PageData] (32 pages for 3csesyll.pdf)                      |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 3. Course Splitter Service (services/course_splitter.py):                     |
|    - Scans each page for course header lines ("Course Code", "Semester")      |
|    - Maps course title & normalizes semester (e.g., "5" -> "V")               |
|    - Segments pages into 9 distinct CourseRawData blocks:                     |
|      BCS501 (p1-3), BCS502 (p4-7), BCS503 (p8-11), BCSL504 (p12-15),        |
|      BCS515A (p16-18), BCS515B (p19-21), BCS515C (p22-25),                   |
|      BCS515D (p26-28), BCS508 (p29-32)                                       |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 4. Book Parser Service (services/book_parser.py):                             |
|    - For each course, isolates the "Suggested Learning Resources" block       |
|    - Truncates at termination markers ("Web links", "Activity Based")         |
|    - Detects section headings:                                                |
|        "Textbooks", "Text Book", "Books"         -> type="text"               |
|        "Reference Books", "Reference Book:", ":" -> type="reference"          |
|    - Rejoins wrapped lines across page breaks (ignoring headers & footers)    |
|    - Splits individual entries & extracts:                                    |
|        * authors, title, publisher, edition, year, type                       |
|    - Total: 39 books (14 text + 25 reference) across the 9 courses            |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 5. Semester Service (services/semester.py):                                   |
|    - Cross-checks header semester ("V") against course code digits (BCS501->5)|
|    - Verifies overall syllabus semester                                      |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
| 6. Router builds SyllabusExtractResponse (schemas.py) and returns HTTP 200    |
+-------------------------------------------------------------------------------+
```

---

## 4. Key Concepts Explained Simply

### A. FastAPI Routes
FastAPI is a modern, high-performance Python web framework based on Starlette and Pydantic. A route maps an HTTP method (`GET`, `POST`) and URL path (`/health`, `/api/extract`) to a Python function. FastAPI automatically validates parameters and generates an interactive Swagger UI at `/docs`.

### B. Pydantic Models (v2)
Pydantic is Python's leading data validation library. When you define a class inheriting from `BaseModel`, Pydantic enforces types at runtime. For example:
```python
class Book(BaseModel):
    title: str = ""
    authors: str = ""
    publisher: str = ""
    edition: str = ""
    year: str = ""
    type: Literal["text", "reference"]
```
If an invalid type is passed (e.g. `type="novel"`), Pydantic rejects it automatically before it causes bugs later in the system.

### C. pdfplumber vs. PyMuPDF (fitz)
- `pdfplumber` is built on top of `pdfminer.six`. It focuses on precise character geometry, bounding boxes, and extracting text and tables from machine-generated PDFs.
- `PyMuPDF` (powered by the MuPDF C-library) is lightning fast and excellent as a resilient fallback for tricky text layouts or PDFs with odd fonts.
- By using `pdfplumber` as our primary extractor and `PyMuPDF` as our secondary fallback, LibreReq gets both high structural fidelity and robust fault tolerance.

### D. Regular Expressions (Regex)
Regular expressions allow pattern matching in text. Key patterns used:
- Course Codes: `^[A-Za-z0-9]{5,16}$`
- Publication Years: `\b(19\d{2}|20\d{2})\b` (matches 1900-2099)
- Editions: `(?:\d+(?:st|nd|rd|th)?|First|Second|...)\s*[Ee]dition`
- Numbered Entries: `^\s*\[?\d+[\.\)\]]\s+` (matches `1. `, `2) `, `[3] `)

### E. Why Rule-Based Extraction over LLMs?
In production engineering, you must choose the right tool for the job. Why did we avoid using an LLM (such as GPT-4 or Gemini) for Phase 1?
1. **Zero Hallucination**: Rule-based extraction copies text *exactly* as printed. An LLM might alter an author's name, fix a typo, or invent an edition year.
2. **Speed & Latency**: A rule-based parser finishes an entire 32-page PDF in under 1 second. Calling an LLM over a network on 32 pages takes 15–45 seconds.
3. **Cost**: Parsing thousands of college syllabi with regex and pdfplumber costs \$0.00. LLMs incur recurring API token fees.
4. **Deterministic & Testable**: The exact same PDF will always produce the exact same result every single time, making automated regression testing airtight.

---

## 5. How to Run and Test the Project

### Prerequisites
- Python 3.11 or higher installed on your system.

### Setup Instructions
1. Open a terminal in the project directory:
   ```bash
   cd c:\Users\Admin\Desktop\Sudharshan\LibreReq\backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the automated test suite:
   ```bash
   python -m pytest tests -v
   ```
   All 12 tests should pass.

### Running the Server
Start the development server with Uvicorn:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Health check**: Open `http://localhost:8000/health` (returns `{"status": "ok"}`)
- **Swagger Documentation**: Open `http://localhost:8000/docs` in your browser.
  - Expand `POST /api/extract`.
  - Click **Try it out**.
  - Choose `samples/3csesyll.pdf`.
  - Click **Execute** to see the extracted JSON with 9 courses and 39 books!

---

## 6. Known Limitations of Phase 1

1. **Scanned / Image PDFs**: This phase relies on machine-readable text layers. Scanned PDFs (pure images without OCR) will return empty text and trigger an unreadable error.
2. **VTU-Style Specificity**: Header detection assumes VTU syllabus format (`Course Code`, `Semester`, `Suggested Learning Resources`). Other university formats (e.g., Anna University, Autonomous college custom layouts) would require adjusting header patterns.
3. **Missing Metadata in Source**: If a professor or syllabus drafter omitted an author or edition year in the syllabus text, LibreReq leaves that field as `""` (per Rule 5: never invent or guess).

### Subsequent Generic Parser Hardening (`fix/all-sem-parser-audit` & `eeda75e`)
- **Expanded Course & Semester Detection (`course_splitter.py`, `semester.py`)**: Supports `<Roman> Semester` headers (e.g., `I Semester`, `II Semester`), `Course Title:` / `Course Code:` colon labels, slash-style 1st-year course codes (e.g., `BCHES102/202`), and semester inference from `^[A-Z]{4,6}([12])\d{2}` when no semester header row is present. Course-code semester digits take priority over mismatching headers (`4e182d5`).
- **Fallback Book Headings & Field Cleanup (`book_parser.py`)**: Falls back to standalone `Textbooks:` / `Reference books` headings when `Suggested Learning Resources:` is absent, strips `TEXT BOOK` / `TEXTBOOK:` prefixes, moves `et al:` / `and <Name>.` fragments back to `authors`, extracts `Revised` editions from `publisher`, and uses `KNOWN_PUBLISHERS` in `config.py` (`340e975`).

---

## 7. Check Your Understanding: 5 Conceptual Questions

Test your knowledge on what you have learned from Phase 1:

1. **Why does LibreReq use both `pdfplumber` and `PyMuPDF`? What is the purpose of the fallback mechanism?**
   *(Hint: Think about what happens if one library fails or extracts empty text from an unusual PDF layer).*

2. **In course code validation, why do we cross-check the Roman numeral semester in the header (`Semester V`) with the first digit in the course code (`BCS501`)?**
   *(Hint: What human drafting error could happen if a 3rd semester subject was copied into a 5th semester syllabus?)*

3. **In `book_parser.py`, why must module lines like `"Textbook 1: Chapter 5: 5.1 to 5.7"` be ignored?**
   *(Hint: What is the difference between a syllabus reading assignment and a complete bibliographic book record?)*

4. **Why do we use Pydantic models for both incoming requests and outgoing responses instead of raw Python dictionaries?**
   *(Hint: Consider type safety, automatic schema validation, and OpenAPI documentation).*

5. **When an entry in the syllabus wraps across two lines or splits across a page break (e.g. `Tata McGraw-` on line 1 and `Hill, 2013.` on line 2), how does the parser correctly reconstruct it?**
   *(Hint: How does line ending with a hyphen differ from normal line breaks, and how are running footers like `12082024` filtered out?)*
