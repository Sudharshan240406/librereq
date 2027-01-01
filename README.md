# LibreReq — Intelligent Book Requirement Management System

> **Full-Stack Intelligent Syllabus Extraction, KSIT Books Indent Template Engine, Excel/PDF Generation & React UI**  
> Built for **KSIT** (Kammavari Sangham Institute of Technology, Bengaluru — affiliated with Visvesvaraya Technological University).

LibreReq automates the academic book requirement indent process. Instead of professors manually reading through 30+ pages of VTU syllabus PDFs and typing textbook and reference book details into spreadsheets, LibreReq extracts each course's requirements automatically via a rule-based extraction engine and produces the official KSIT Books Indent in both Excel (`.xlsx`) and PDF formats.

---

## 🛠 Tech Stack

- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy, SQLite, Uvicorn
- **Extraction & PDF Engine**: pdfplumber, PyMuPDF (fitz), openpyxl, LibreOffice (Calc headless), ReportLab
- **Frontend**: React 18, Vite, Plain CSS (responsive KSIT navy/white theme)
- **Testing**: pytest, pytest-asyncio, Playwright, Vitest, Testing Library
- **Deployment**: Multi-stage Docker, Render (`render.yaml`), Railway

---

## 📂 Project Architecture

```text
librereq/
├── Dockerfile                      # Multi-stage production build (Node + Python + LibreOffice)
├── render.yaml                     # Render infrastructure blueprint with environment variables
├── frontend/                       # React + Vite Client Application
│   ├── index.html                  # HTML5 entry point
│   ├── vite.config.js              # Vite config with proxy & Vitest runner
│   ├── src/
│   │   ├── App.jsx                 # State machine (UPLOAD, PROCESSING, RESULT, ERROR)
│   │   ├── components/             # UploadView, ProcessingView, ResultView, ErrorView
│   │   └── utils/errorMapper.js    # Plain language error mappings
│   └── src/test/                   # Vitest unit & component integration tests
├── backend/                        # FastAPI Application
│   ├── requirements.txt            # Python dependencies
│   ├── .env.example                # Example configuration settings
│   ├── app/
│   │   ├── main.py                 # FastAPI application, SPA router, request logging, /health
│   │   ├── config.py               # Central settings (CLASS_STRENGTH, WATERMARK_TEXT, etc.)
│   │   ├── schemas.py              # Pydantic v2 output and request contracts
│   │   ├── routers/                # extract.py, process.py, download.py
│   │   └── services/               # book_parser, course_splitter, pdf_generator, watermark, cleanup
│   ├── templates/
│   │   └── ksit_books_indent.json  # Declarative KSIT Books Indent form structure
│   ├── samples/
│   │   ├── 3csesyll.pdf            # VTU 5th Sem CSE reference syllabus
│   │   ├── Books_Indent__UG-2026_Odd__.xlsx # Official KSIT sample form
│   │   └── more/                   # Drop additional syllabus PDFs here for batch verification
│   ├── scripts/
│   │   ├── compare_with_sample.py  # Compares generated Excel against official KSIT sample
│   │   └── batch_check.py          # Batch syllabus tester across backend/samples/more/
│   └── tests/                      # Pytest suite & Playwright end-to-end tests
└── docs/
    ├── PHASE1_NOTES.md             # Phase 1 learning guide
    ├── PHASE2_NOTES.md             # Phase 2 learning guide
    ├── PHASE3_NOTES.md             # Phase 3 learning guide
    ├── DEPLOYMENT.md               # Step-by-step deployment guide
    └── USER_GUIDE.md               # One-page guide for professors.......................
```

---

## 🚀 Quickstart

### 1. Unified Single-Service (Production Mode)
Build the frontend and run the entire application as a single service from one port:

```bash
# 1. Build the frontend
cd frontend
npm install
npm run build
cd ..

# 2. Run FastAPI (serves both API and React frontend)
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir backend
```
- Open `http://localhost:8000` to use the web application.
- API Documentation (Swagger UI): `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 2. Development Mode
Run backend and frontend independently with live hot-reloading:

```bash
# Terminal 1: Backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend --reload

# Terminal 2: Frontend
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` (API calls automatically proxied to `http://localhost:8000`).

---

## 🧪 Testing

### Backend Unit & Integration Tests (pytest)
```bash
pytest backend/tests -v
```
Executes all unit tests, safety check assertions, watermark tests, and hardening tests.

### Frontend Component Tests (Vitest)
```bash
cd frontend
npm test
```
Executes Vitest and Testing Library assertions for all 4 UI states, error code translations, and the watermark switch.

### Autonomous Playwright End-to-End Tests
```bash
pytest backend/tests/test_playwright_e2e_full.py -v
```
Drives a real headless browser through upload, processing, Excel download verification (openpyxl), PDF watermark toggle verification (PyMuPDF), error screens, and mobile viewport responsive checks (360px).

### Batch Syllabus Verification
```bash
python backend/scripts/batch_check.py
```
Processes all PDFs in `backend/samples/more/` and displays a formatted summary table.

### Compare with Official Sample Form
```bash
python backend/scripts/compare_with_sample.py backend/samples/Books_Indent__UG-2026_Odd__.xlsx backend/storage/check/Books_Indent_generated.xlsx
```

---

## 🐳 Docker Deployment

```bash
# Build multi-stage image
docker build -t librereq:latest .

# Run container
docker run -d -p 8000:8000 --name librereq librereq:latest
```

---

## 📖 Documentation
- [docs/USER_GUIDE.md](file:///c:/Users/Admin/Desktop/Sudharshan/LibreReq/docs/USER_GUIDE.md): One-page user guide for professors.
- [docs/DEPLOYMENT.md](file:///c:/Users/Admin/Desktop/Sudharshan/LibreReq/docs/DEPLOYMENT.md): Deployment instructions for Render, Railway, and Docker.
- [docs/PHASE3_NOTES.md](file:///c:/Users/Admin/Desktop/Sudharshan/LibreReq/docs/PHASE3_NOTES.md): In-depth student learning guide for Phase 3.
