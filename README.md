# LibreReq — Intelligent Book Requirement Management System

> **Phase 1: Project Skeleton & Syllabus Extraction API**
> Built for KSIT (Kammavari Sangham Institute of Technology, Bengaluru — VTU affiliated).

LibreReq automates the academic book indent process. Instead of professors manually reading through 30+ pages of VTU syllabus PDFs and typing textbook and reference book details into spreadsheets, LibreReq extracts each course's requirements automatically via a rule-based extraction engine.

---

## 🛠 Tech Stack

- **Python 3.11+**
- **FastAPI**: Modern, fast web framework for APIs.
- **Pydantic v2**: Strict data validation and typed serialization.
- **pdfplumber & PyMuPDF (fitz)**: Dual-layer PDF text and layout extraction engine.
- **pytest & pytest-asyncio**: Unit and automated integration testing.
- **uvicorn**: Lightning-fast ASGI production server.

---

## 📂 Project Structure

```text
librereq/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point, error handlers, and route registration
│   │   ├── config.py            # Configuration settings (CLASS_STRENGTH = 180, MAX_UPLOAD_MB = 20)
│   │   ├── schemas.py           # Pydantic v2 data models (Book, Course, SyllabusExtractResponse)
│   │   ├── routers/
│   │   │   └── extract.py       # POST /api/extract endpoint
│   │   └── services/
│   │       ├── pdf_reader.py    # pdfplumber reading with PyMuPDF fallback
│   │       ├── course_splitter.py # Page segmentation by course headers
│   │       ├── book_parser.py   # Rule-based book field parser
│   │       └── semester.py      # Roman/digit conversion & semester cross-check
│   ├── tests/
│   │   ├── test_extract.py      # Integration tests & bad input contract tests
│   │   └── test_services.py     # Unit tests for core services
│   ├── samples/
│   │   └── 3csesyll.pdf         # Sample VTU 5th Sem CSE Syllabus
│   └── requirements.txt         # Project dependencies
├── docs/
│   └── PHASE1_NOTES.md          # Comprehensive learning guide for 2nd-year students
├── README.md                    # Project documentation
└── .gitignore                   # Ignored files (caches, venvs, binaries)
```

---

## 🚀 Quickstart

### 1. Installation
Clone the repository and install the backend requirements:

```bash
cd backend
pip install -r requirements.txt
```

### 2. Run Automated Tests
Execute the pytest suite:

```bash
python -m pytest tests -v
```

All 12 tests will run and verify:
- `GET /health` status
- 9 courses extracted from `samples/3csesyll.pdf`
- 39 total books (14 textbooks + 25 reference books)
- Exact counts per course (`BCS501`: 2+2, `BCS502`: 1+3, `BCS503`: 1+5, `BCSL504`: 2+0, `BCS515A`: 2+0, `BCS515B`: 1+4, `BCS515C`: 2+3, `BCS515D`: 1+0, `BCS508`: 2+8)
- Exact records for Pressman, Jalote, Hans van Vliet, Hopcroft, Forouzan, Russell & Norvig
- Bad input error responses (non-PDF, empty file, oversized file, no courses found)

### 3. Start the Server
Run the FastAPI development server:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Interactive API Docs (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Alternative Docs (ReDoc)**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 📡 API Endpoints

### 1. Health Check
- **`GET /health`**
- **Response**:
  ```json
  {
    "status": "ok"
  }
  ```

### 2. Extract Syllabus
- **`POST /api/extract`**
- **Content-Type**: `multipart/form-data`
- **Parameter**: `file` (Binary PDF document)
- **Success Response (200 OK)**:
  ```json
  {
    "semester": "V",
    "class_strength": 180,
    "courses": [
      {
        "course_code": "BCS501",
        "course_title": "Software Engineering & Project Management",
        "semester": "V",
        "books": [
          {
            "title": "Software Engineering-A Practitioners approach",
            "authors": "Roger S. Pressman",
            "publisher": "Tata McGraw Hill",
            "edition": "7th Edition",
            "year": "",
            "type": "text"
          },
          {
            "title": "An Integrated Approach to Software Engineering",
            "authors": "Pankaj Jalote",
            "publisher": "Wiley India",
            "edition": "",
            "year": "",
            "type": "reference"
          }
        ]
      }
    ],
    "warnings": []
  }
  ```

- **Error Responses**:
  - `400 Bad Request`: `{"error_code": "INVALID_FILE_TYPE", "message": "Uploaded file is not a PDF"}`
  - `400 Bad Request`: `{"error_code": "EMPTY_FILE", "message": "Uploaded file is empty (0 bytes)"}`
  - `413 Payload Too Large`: `{"error_code": "FILE_TOO_LARGE", "message": "File size exceeds maximum allowed limit of 20 MB"}`
  - `422 Unprocessable Entity`: `{"error_code": "UNREADABLE_PDF", "message": "PDF is password protected or corrupted"}`
  - `422 Unprocessable Entity`: `{"error_code": "NO_COURSES_FOUND", "message": "No courses found in the uploaded syllabus PDF"}`

---

## 📖 Learning Notes
For an in-depth breakdown designed for students explaining regex patterns, request lifecycles, and why rule-based extraction was chosen over LLMs, see [`docs/PHASE1_NOTES.md`](docs/PHASE1_NOTES.md).
