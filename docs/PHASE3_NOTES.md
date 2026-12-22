# LibreReq Phase 3 — Student Learning Notes

Welcome to **Phase 3 of LibreReq**! In Phase 1, we built the rule-based syllabus extraction engine. In Phase 2, we built the template-driven KSIT Books Indent generator (Excel and PDF) and SQLite persistence layer. In Phase 3, we bring everything together into a complete, hardened, production-ready full-stack application with a responsive React UI, on-demand PDF watermarking, robust background workers, and single-container deployment.

---

## 1. What Was Built in Phase 3

1. **Modern React + Vite Frontend (`frontend/`)**:
   - Single-page application architecture with four distinct states: `UPLOAD`, `PROCESSING`, `RESULT`, and `ERROR`.
   - Official KSIT logo (`frontend/public/ksit-logo.png`) rendered inside the header badge (`frontend/src/App.jsx`, `frontend/src/App.css`, commit `f90a438`), replacing the earlier plain `"KSIT"` text placeholder, paired with the `unslop` UI polish pass (`dfe560e`).
   - Client-side pre-validation checking file extension (`.pdf`), emptiness (0 bytes), and file size limit (20 MB).
   - Animated status spinner with rotating progress status messages (*"Reading syllabus"*, *"Finding books"*, *"Building Excel and PDF"*).
   - 120-second timeout controller (`AbortController`) with user-friendly plain language error messaging.
   - Result screen featuring summary statistics, Download Excel button, Download PDF button, an accessible KSIT watermark toggle switch, a calm warnings notice, and a collapsible read-only book preview table.
   - Plain-language error code mapping (`INVALID_FILE_TYPE`, `EMPTY_FILE`, `FILE_TOO_LARGE`, `SCANNED_PDF_NOT_SUPPORTED`, `NO_COURSES_FOUND`, timeout, network error).

2. **On-Demand PDF Watermark Engine (`PyMuPDF`)**:
   - Stored master PDF remains completely clean in storage.
   - Watermarks are applied dynamically on download via `GET /api/download/{id}/pdf?watermark=true|false`.
   - Watermark text rendered diagonally (~45°) in light grey with 14% opacity behind the table content (`overlay=False`), ensuring table data is never obscured.
   - Optional college logo supported when `backend/assets/ksit_logo.png` is $\ge 600\text{ px}$ wide.
   - UI switch remembers user preference in `localStorage`.

3. **Backend Hardening & Concurrency Protection**:
   - Concurrency lock (`threading.Lock`) ensuring only one LibreOffice headless conversion runs at a time.
   - Isolated temporary profile directory (`-env:UserInstallation`) per conversion, preventing lockfile contention.
   - 60-second subprocess timeout with seamless, automatic fallback to the ReportLab engine.
   - Automated storage retention worker deleting temporary files older than 24 hours on startup and every hour.
   - Non-intrusive request logging middleware recording request ID, content length, status, and duration without logging file contents.
   - Enhanced `/health` endpoint reporting system readiness, LibreOffice availability, and active indent templates.

4. **Single-Service Deployment Architecture**:
   - Multi-stage `Dockerfile` (Node.js frontend builder + Python 3.11 runtime with LibreOffice Calc and fonts).
   - FastAPI serves the built React bundle (`frontend/dist`) directly from root (`/`) with SPA fallback, eliminating CORS entirely.
   - Ready-to-deploy `render.yaml` infrastructure-as-code blueprint.

---

## 2. Complete Project Architecture & Folder Map

```text
librereq/
├── Dockerfile                      # Multi-stage production build (Node + Python + LibreOffice)
├── .dockerignore                   # Excludes caches, temporary storage, and local dependencies
├── render.yaml                     # Render infrastructure blueprint with environment variables
├── README.md                       # Comprehensive project overview and quickstart guide
├── frontend/                       # React + Vite Client Application
│   ├── index.html                  # HTML5 entry point with responsive viewport
│   ├── public/
│   │   └── ksit-logo.png           # Official KSIT emblem displayed in the header badge
│   ├── package.json                # React 18, Vite, Vitest, Testing Library dependencies
│   ├── vite.config.js              # Vite configuration with /api proxy and Vitest runner
│   └── src/
│       ├── main.jsx                # React root mount
│       ├── App.jsx                 # Main state machine (UPLOAD, PROCESSING, RESULT, ERROR)
│       ├── App.css                 # KSIT navy/white styling, accessible components, responsive rules
│       ├── components/
│       │   ├── UploadView.jsx      # Drag-and-drop zone and file picker
│       │   ├── ProcessingView.jsx  # Rotating status and animated progress indicator
│       │   ├── ResultView.jsx      # Summary metrics, download buttons, watermark switch, preview
│       │   └── ErrorView.jsx       # Plain-language error screen with "Try again" action
│       ├── utils/
│       │   └── errorMapper.js      # Translates machine error codes into friendly user explanations
│       └── test/
│           ├── setup.js            # Vitest testing-library/jest-dom setup
│           ├── App.test.jsx        # Component and state integration tests
│           └── errorMapper.test.js # Error code mapping unit tests
├── backend/
│   ├── requirements.txt            # Python dependencies (FastAPI, PyMuPDF, openpyxl, reportlab, etc.)
│   ├── .env.example                # Example environment variables template
│   ├── app/
│   │   ├── main.py                 # FastAPI application, request logging, /health, and SPA static router
│   │   ├── config.py               # Central configuration with environment variable overrides
│   │   ├── schemas.py              # Pydantic v2 data contracts (ProcessResponse, Book, Course)
│   │   ├── db/
│   │   │   ├── models.py           # SQLAlchemy SQLite database models
│   │   │   └── session.py          # Database session factory and init_db()
│   │   ├── routers/
│   │   │   ├── extract.py          # POST /api/extract (JSON-only syllabus extraction)
│   │   │   ├── process.py          # POST /api/process (Full extraction, Excel/PDF generation, DB save)
│   │   │   └── download.py         # GET /api/download/{id}/{xlsx|pdf} with watermark control
│   │   └── services/
│   │       ├── pdf_reader.py       # pdfplumber with PyMuPDF fallback and scanned PDF detector
│   │       ├── course_splitter.py  # Segments syllabus into individual courses and course codes
│   │       ├── book_parser.py      # Rule-based book field extraction and safety checks
│   │       ├── semester.py         # Roman numeral conversion and semester validation
│   │       ├── template_engine.py  # Loads JSON templates and prepares formatted indent rows
│   │       ├── excel_generator.py  # Builds official KSIT landscape Excel workbook
│   │       ├── pdf_generator.py    # Dual PDF generator (Hardened LibreOffice + ReportLab fallback)
│   │       ├── watermark.py        # PyMuPDF diagonal watermark and optional logo injector
│   │       └── cleanup.py          # Storage retention worker deleting files > 24 hours old
│   ├── templates/
│   │   └── ksit_books_indent.json  # Declarative KSIT Books Indent form structure
│   ├── samples/
│   │   ├── 3csesyll.pdf            # Benchmark VTU 5th Sem CSE Syllabus PDF
│   │   ├── Books_Indent__UG-2026_Odd__.xlsx # Official KSIT sample benchmark spreadsheet
│   │   └── more/                   # Directory for testing additional syllabus files
│   │       └── README.md
│   ├── scripts/
│   │   ├── compare_with_sample.py  # Validates generated Excel against official KSIT sample form
│   │   └── batch_check.py          # Batch syllabus tester across backend/samples/more/
│   └── tests/
│       ├── test_extract.py         # Phase 1 extraction and safety check tests
│       ├── test_phase2.py          # Phase 2 processing, storage, and pagination tests
│       ├── test_services.py        # Semester and book parser unit tests
│       ├── test_watermark.py       # PDF watermarking and logo unit tests
│       ├── test_hardening.py      # LibreOffice fallback, cleanup job, and /health tests
│       ├── test_playwright_watermark.py # Watermark toggle Playwright test
│       └── test_playwright_e2e_full.py  # Full end-to-end browser test
└── docs/
    ├── PHASE1_NOTES.md
    ├── PHASE2_NOTES.md
    ├── PHASE3_NOTES.md             # This comprehensive learning guide
    ├── DEPLOYMENT.md               # Student deployment guide
    └── USER_GUIDE.md               # One-page guide for professors
```

---

## 3. How a Click in the UI Travels Through the Entire System

Here is the complete path of user interaction when a professor uploads a syllabus PDF:

```text
[Professor Browser]
  │
  ├─ 1. Selects "syllabus.pdf" in UploadView.jsx
  ├─ 2. React validates file type (.pdf) and size (<= 20 MB)
  ├─ 3. Switches state to PROCESSING (animated spinner & rotating messages)
  ├─ 4. Sends multipart/form-data POST /api/process (with 120s AbortController)
  ▼
[FastAPI: app/main.py]
  │
  ├─ 5. Request Logging Middleware records request ID, method, and content length
  ├─ 6. Passes request to app/routers/process.py
  ▼
[Processing Pipeline: app/routers/process.py]
  │
  ├─ 7. pdf_reader.py: Extracts raw text (pdfplumber; falls back to PyMuPDF if corrupted)
  ├─ 8. course_splitter.py: Segments text into courses and normalizes course codes
  ├─ 9. book_parser.py: Parses authors, titles, publishers, editions, and years rule-based
  ├─ 10. db/models.py: Persists syllabus, courses, and books to SQLite database
  ├─ 11. excel_generator.py: Generates official KSIT landscape Excel (.xlsx) file
  ├─ 12. pdf_generator.py: Converts Excel to PDF via LibreOffice (or falls back to ReportLab)
  │      Enforces last page data row minimum (>= 2 books + signature block)
  ├─ 13. Returns ProcessResponse JSON containing download URLs and extracted courses
  ▼
[React UI: ResultView.jsx]
  │
  ├─ 14. Switches state to RESULT
  ├─ 15. Displays summary statistics (Semester, Course Count, Total Books)
  ├─ 16. Displays "Please check these entries" notice if warnings exist
  ├─ 17. Populates collapsible preview table
  ├─ 18. Reads localStorage for watermark preference (defaults to true)
  ├─ 19. Dynamically constructs Download PDF URL: /api/download/{id}/pdf?watermark=true
  ▼
[User Clicks "Download PDF"]
  │
  ├─ 20. Browser requests GET /api/download/{id}/pdf?watermark=true
  ├─ 21. download.py checks if watermarking is requested
  ├─ 22. watermark.py: Stamps diagonal text and optional logo using PyMuPDF (overlay=False)
  ├─ 23. Delivers watermarked PDF file to professor's browser
```

---

## 4. How the Watermark Works

1. **Storage Integrity**:
   - When a syllabus is processed, the generated PDF stored on disk (`Books_Indent_{id}.pdf`) is completely clean (unwatermarked).
2. **On-Demand Stamping**:
   - When the user downloads the PDF with `?watermark=true`, PyMuPDF opens the PDF in memory.
   - For every page:
     - Calculates the page center coordinates.
     - Inserts the diagonal text (`morph=(center, Matrix(-45))`) using a light grey color (`(0.75, 0.75, 0.75)`) and $14\%$ opacity.
     - Crucially, `overlay=False` is passed, drawing the watermark **behind** existing text and table borders.
     - If `backend/assets/ksit_logo.png` is found and is $\ge 600\text{ px}$ wide, the logo is placed centered behind the table with $10\%$ opacity.
   - The result is cached at `Books_Indent_{id}_watermarked.pdf` for high performance on repeated downloads.
   - When `?watermark=false` is requested, the clean stored master file is returned directly.

---

## 5. How the Single-Service Deployment Works

In development, we typically run two servers: Vite on port 3000 and FastAPI on port 8000. In production, we deploy a **single unified container**:
1. During Docker build (`Stage 1`), Node.js runs `npm run build`, producing optimized static HTML, CSS, and JS files in `frontend/dist`.
2. In `Stage 2`, Python copies `frontend/dist`.
3. In `main.py`, FastAPI mounts `frontend/dist/assets` at `/assets` and handles SPA client-side routing at `/{full_path:path}` by returning `frontend/dist/index.html`.
4. All `/api/*` endpoints and `/health` take routing priority.
5. Because frontend and backend share the exact same origin (`http://your-host:8000`), **CORS errors are fundamentally eliminated**, and deployment requires only one cloud service instance.

---

## 6. Environment Variables Reference

| Variable | Default Value | Purpose |
|---|---|---|
| `PORT` | `8000` | Port listened to by the web server |
| `CLASS_STRENGTH` | `180` | Default student strength per semester course section |
| `MAX_UPLOAD_MB` | `20` | Maximum upload limit for VTU syllabus PDFs |
| `WATERMARK_TEXT` | `K.S. INSTITUTE OF TECHNOLOGY` | Diagonal text stamped on watermarked PDFs |
| `WATERMARK_ENABLED_DEFAULT` | `true` | Default watermark state for API downloads |
| `DEPARTMENT_NAME` | `Computer Science & Engineering` | Department name shown on row 4 of the indent |
| `STORAGE_DIR` | `backend/storage` | Directory where generated indents and SQLite DB reside |
| `FRONTEND_DIST` | `frontend/dist` | Directory containing built React static assets |

---

## 7. Known Limitations

1. **Scanned Image PDFs**:
   - LibreReq is rule-based and extracts digital text streams. Scanned photocopies without OCR cannot be parsed and will cleanly return `SCANNED_PDF_NOT_SUPPORTED`.
2. **Ephemeral Cloud Storage**:
   - On free tier container platforms (like Render or Railway), container restarts wipe local disk storage. Previous download links will expire after a redeploy unless a persistent disk volume is mounted.
3. **Cold Starts**:
   - Free tier cloud instances spin down during periods of inactivity. The initial request to wake the container may take 30–50 seconds.

### Post-Phase 3 Updates (Split Deployment & Peer Verification)
- **Vercel + Render Split Deployment**: Alongside the single-service container, `frontend/src/api.js` (`VITE_API_BASE_URL`) and backend `ALLOWED_ORIGINS` CORS support allow hosting the React frontend on Vercel and the Docker backend on Render, with an automatic 5-second `/health` cold-start notice in `UploadView.jsx` (see `docs/DEPLOY_VERCEL.md`).
- **PDF Layout & Font Hardening (`e8a85e4`, `05c1d28`)**: Added `fonts-crosextra-carlito` in `Dockerfile` and an automatic `fit_width` fallback (`pdf_layout` in `/api/process`) to prevent horizontal column clipping on Linux LibreOffice exports.
- **Peer Verification Workflow (`docs/verification/`)**: Added unverified extraction reports for all 10 unique syllabus PDFs (`docs/verification/SUMMARY.md`, updated in `eeda75e`), with peer-verified PRs merged to `main` for 7th sem (PR #1 `cee4e41`, `44fc268` by Vanitha O) and 6th sem (PR #2 `1b38e19`, `093fd75` by Shubhashree V S).
- **Pre-Viva Hardening & Test Count**: `/api/process` now rejects zero-book extractions with `422 NO_BOOKS_FOUND` (mapped in `errorMapper.js`), and `/docs`, `/redoc`, and `/openapi.json` are disabled when `ENV=production` or `DISABLE_DOCS=true` (while `/health` stays enabled). Current test suite status: **64 backend `pytest` tests passed** (`pytest backend/tests`) and **22 frontend Vitest tests passed**.

---

## 8. Check Your Understanding Questions

### Q1: Why is `overlay=False` critical when stamping watermarks in PyMuPDF?
**Answer:** `overlay=False` instructs PyMuPDF to render the watermark stream into the background layer of the PDF page, beneath all existing vector lines and text characters. If set to `True`, the watermark would be drawn on top of the table text, potentially reducing the legibility of book titles and author names.

### Q2: Why does LibreOffice conversion require `-env:UserInstallation` and concurrency locking in a web backend?
**Answer:** Headless LibreOffice uses a user profile directory to maintain internal state and locks. If multiple concurrent requests trigger `soffice` simultaneously against the same default profile, LibreOffice instances crash or hang waiting for lock acquisition. Using a concurrency lock (`threading.Lock`) ensures only one conversion runs at a time, and a unique `-env:UserInstallation` path provides isolated scratch space for each conversion.

### Q3: How does the client-side pre-validation in `UploadView.jsx` improve system reliability?
**Answer:** Client-side validation checks file size and `.pdf` extension immediately in the browser before the file is uploaded. This saves server bandwidth, avoids processing invalid or oversized files, provides instant feedback to the user, and eliminates unnecessary load on the backend.

### Q4: Why does LibreReq serve `frontend/dist` from FastAPI rather than hosting frontend and backend on separate servers?
**Answer:** Serving both from FastAPI creates a unified single-service application. It simplifies deployment to a single container on Render/Railway, eliminates cross-origin resource sharing (CORS) security configuration overhead, and ensures API and UI versions are always deployed in lockstep.

### Q5: What happens if a professor uploads a VTU syllabus where a course code is misspelled (e.g. `BAI515A` instead of `BCS515A`)?
**Answer:** LibreReq's rule-based course splitter detects that the department prefix (`BAI`) deviates from the syllabus standard (`BCS`) for that degree program. It automatically normalizes the course code to `BCS515A`, proceeds with extraction without crashing, and adds a warning to the response. In the UI, this warning is surfaced in a calm yellow box titled *"Please check these entries"* so the professor can verify the correction.
