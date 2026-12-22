# LibreReq (BCS586) — Viva Preparation Guide & Known Limitations

An honest, examiner-ready reference covering LibreReq's real edge cases, design trade-offs, security posture, deployment constraints, and verified test results. Every claim below reflects the actual codebase (`backend/`, `frontend/`, `docs/verification/`).

---

## 1. Zero-Book / Spaceless PDF Edge Case (`BCHES102.pdf`)

- **Why it happens:** Some 1st-year VTU PDFs such as `samples/BCHES102.pdf` encode text without inter-word spaces (e.g., `CIEMarks`, `SEEMarks`, `TotalHoursofPedagogy`). Because `backend/app/services/book_parser.py` looks for spaced section markers like `"suggested learning resources"` and standalone `Textbooks:` / `Reference books` headings, it finds `0` books even though `course_splitter.py` detects the course header (`BCHES102/202`).
- **How `/api/process` handles it:** Previously, `POST /api/process` returned `200 OK` and produced an empty 0-book Excel/PDF behind a green `"Books Indent is ready"` screen. With the pre-viva fix in `backend/app/routers/process.py` (tested in `test_process_zero_books_returns_422` and mapped in `frontend/src/utils/errorMapper.js`), any extraction with `book_count == 0` now returns `HTTP 422` with `error_code: "NO_BOOKS_FOUND"` before database writes or Excel/PDF generation.
- **Note for live demo:** Make sure the pre-viva fix is committed, pushed, and redeployed to Render before uploading `BCHES102.pdf` live.

---

## 2. Regex Fragility vs. LLM Extraction

- **Why deterministic regex was chosen:** For structured institutional forms, rule-based parsing (`pdfplumber` + `PyMuPDF` + regex + `KNOWN_PUBLISHERS` in `backend/app/config.py`) gives zero inference cost, zero hallucinations (text is copied exactly as printed), sub-second parsing, deterministic regression testing against golden JSON files (`golden_3csesyll.json`, `golden_34cscommsyll.json`), and full data privacy.
- **What happens if VTU changes its PDF layout:** Hard header or section-marker changes (new column orders, renamed headings, or spaceless font encodings) can reduce recall or produce warnings. Because `course_splitter.py`, `semester.py`, and `book_parser.py` are isolated services, only the relevant rule patterns need updating—not the frontend, template engine, or export layer.
- **How V2 hybrid LLM fallback solves this:** V2 can keep the fast deterministic parser as Stage 1 and invoke a structured LLM parser strictly as a fallback when `book_count == 0` or an entry emits a high-severity boundary warning, keeping routine syllabi fast and free while recovering edge-case layouts.

---

## 3. No OCR for Scanned PDFs

- **Why only digital PDFs work:** LibreReq reads embedded text streams via `pdfplumber` with a `PyMuPDF` (`fitz`) fallback in `backend/app/services/pdf_reader.py`. It does not bundle an OCR engine such as Tesseract, which would substantially increase Docker image size, RAM usage, and CPU latency on free-tier hosting.
- **How image-based PDFs behave:** When a PDF contains no extractable text, `read_pdf()` raises `PDFReadError` with `SCANNED_PDF_NOT_SUPPORTED`, `/api/process` returns `HTTP 422`, and `UploadView.jsx` / `ErrorView.jsx` displays a plain-language message instructing the user to upload a digital VTU syllabus PDF.

---

## 4. Source PDF Typos & Warnings (`4th sem syllabus.pdf`)

- **Semester mismatch warnings (`1BCS401`, `1BCS403`, `1BCS404`):** In `samples/4th sem syllabus.pdf`, VTU's own header tables contain copy-paste typos listing `Semester 3` inside 4th-semester courses. `resolve_course_semester()` in `backend/app/services/semester.py` prioritizes the semester digit inside the course code (`4` → `IV`) so the Excel and PDF outputs are correct, while transparently emitting a mismatch warning so faculty know a correction was applied.
- **Documentation links in `1BCSL406A`:** Three entries are online documentation resources (e.g., *React Router Team, React Router Documentation and API Reference*, *Testing Library Community*, and *Official React Documentation*) rather than standard books with ISBN/publisher punctuation. LibreReq keeps them rather than silently dropping them and surfaces plain-language warnings under *"Please check these entries"* so a professor can decide whether to exclude them from library procurement.

---

## 5. Security, Rate Limiting & Production Exposure

- **Public `/docs` (Swagger UI) exposure:** By default in development, FastAPI serves `/docs`, `/redoc`, and `/openapi.json`, and the live Render instance returned `200 OK` on `/docs` during audit. The pre-viva fix in `backend/app/config.py` and `backend/app/main.py` disables `/docs`, `/redoc`, and `/openapi.json` whenever `ENV=production` or `DISABLE_DOCS=true` is set, while keeping `/health` enabled.
- **No authentication or rate limiting:** By design, LibreReq is a zero-login faculty utility, which means a public endpoint that spawns headless LibreOffice (`soffice`) has no built-in per-IP throttling. As a partial safeguard, `pdf_generator.py` serializes conversions with a `threading.Lock`, isolates each run via `-env:UserInstallation`, and enforces a 60-second subprocess timeout falling back to ReportLab. Adding rate limiting (e.g., SlowAPI) and authentication is appropriate if opened beyond campus use.
- **File upload validation & cleanup:** Both client (`UploadView.jsx`) and server (`process.py`, `extract.py`) enforce `.pdf` extension, non-empty size, and a `20 MB` cap (`MAX_UPLOAD_MB`). Disk filenames use generated UUIDs (preventing path traversal), `pdf_reader.py` validates actual PDF streams (`400`/`422` on renamed `.txt` or corrupt files), and `backend/app/services/cleanup.py` deletes stored uploads/exports older than 24 hours on startup and hourly.

---

## 6. Performance & Deployment Limitations

- **Render free-tier cold start (~30–50 s):** Render spins down idle free-tier containers. Opening `https://librereq.onrender.com/health` 1–2 minutes before a live demo wakes the container so uploads do not wait near the frontend's 120-second `AbortController` timeout. The UI also pings `/health` on load and displays a cold-start notice if it takes more than 5 seconds.
- **Sequential LibreOffice latency:** To prevent concurrent `soffice` profile crashes and stay within container memory limits, conversions run one at a time via `threading.Lock`. A single syllabus takes roughly 7–17 seconds locally (longer under free-tier CPU throttling), making parallel heavy uploads queue sequentially.
- **Cross-origin `<a download>` behavior:** In split hosting (`librereq.vercel.app` → `librereq.onrender.com`), browsers ignore the HTML `download` attribute on cross-origin URLs. Downloads succeed cleanly because `backend/app/routers/download.py` sends `Content-Disposition: attachment; filename="Books_Indent_<Sem>_Sem.<ext>"`, and CORS explicitly exposes `Content-Disposition`.

---

## 7. Testing & Documentation Consistency

- **Automated test counts (verified locally):**
  - **Backend (`pytest backend/tests`):** **64 passed, 0 failed** (includes `test_process_zero_books_returns_422`, golden benchmarks `golden_3csesyll.json` [39 books] and `golden_34cscommsyll.json` [42 books], `test_pdf_layout.py`, `test_watermark.py`, `test_hardening.py`, `test_cors.py`, `test_semester_priority.py`, `test_all_sem_parser_audit.py`, Playwright E2E tests, and local `test_watermark_service.py`).
  - **Frontend (`npm test -- --run` in `frontend/`):** **22 passed, 0 failed** across 4 Vitest files (`App.test.jsx`, `ShelfLoader.test.jsx`, `errorMapper.test.js`, `api.test.js`).
- **Peer-verification workflow (`docs/verification/`):** Automated unverified reports were generated for all 10 unique PDFs in `docs/verification/SUMMARY.md` (commit `eeda75e`), with manual sign-off PRs merged to `main` for 7th sem (`cee4e41` / `44fc268`, verified by Vanitha O) and 6th sem (`1b38e19` / `093fd75`, verified by Shubhashree V S).
- **Known minor UI polish:** `ResultView.jsx` displays `"across {courses.length} courses"` without singular/plural branching (e.g., `"1 courses"` for a single-course PDF). Also ensure `docs/LibreReq_Project_Report.docx` has `[Guide Name]`, `[Designation]`, pasted Chapter 7 screenshots, and the synced test count (`64`) updated before final printing.

---

## 8. Rapid-Fire "Tricky Examiner" Q&A (10 Questions)

**Q1: Why didn't you just use GPT/Gemini to extract every syllabus PDF?**
We chose deterministic rules first because they cost `$0` per syllabus, never hallucinate or silently alter author typos, run in under a second, and pass repeatable golden-file regression tests. An LLM fallback is planned in V2 strictly for malformed PDFs where rule-based parsing fails.

**Q2: What happens if I upload a scanned photocopy of a syllabus?**
LibreReq rejects it with `HTTP 422` (`SCANNED_PDF_NOT_SUPPORTED`) and explains that the PDF lacks readable digital text. We intentionally omitted OCR to keep the container lightweight and avoid silently introducing OCR character errors into library purchase orders.

**Q3: What happens if a PDF has a valid course header but zero detectable books, like `BCHES102.pdf`?**
Because `BCHES102.pdf` uses a spaceless text encoding, regex misses its book list. Our pre-viva fix in `backend/app/routers/process.py` now catches `book_count == 0` and returns `HTTP 422` (`NO_BOOKS_FOUND`) instead of letting a user download an empty indent sheet.

**Q4: What if VTU puts the wrong semester inside a course header table?**
In `samples/4th sem syllabus.pdf`, VTU actually prints `Semester 3` inside `1BCS401`, `1BCS403`, and `1BCS404`. `semester.py` trusts the semester digit inside the course code first (`4` → `IV`) and logs a clear mismatch warning so the professor knows why it was overridden.

**Q5: How do you guarantee the exported PDF matches the official KSIT Excel sheet?**
Excel is built from the declarative JSON template `backend/templates/ksit_books_indent.json` and validated against the official sample workbook by `backend/scripts/compare_with_sample.py`. Headless LibreOffice converts that exact `.xlsx` to A4 landscape PDF using Carlito (Calibri-metric) fonts, with an automatic `fit_width` check verifying both `"Sl"` and `"Principal"` appear on page 1.

**Q6: How does the PDF watermark avoid obscuring book titles?**
The stored master PDF is always kept clean. When `?watermark=true` is requested on download, `backend/app/services/watermark.py` stamps diagonal light-grey text (~45°, ~14% opacity) using PyMuPDF with `overlay=False`, placing it behind table text and borders without changing page count or layout.

**Q7: What stops a malicious user from uploading a 100 MB file or exploiting filenames?**
Uploads are capped at `20 MB` on both client and server (`413 FILE_TOO_LARGE`), non-PDF extensions and fake headers are rejected (`400`/`422`), and stored files use generated UUIDs instead of user-supplied filenames—so path traversal strings never touch the filesystem.

**Q8: Why use a `threading.Lock` around LibreOffice?**
Concurrent headless `soffice` processes contend on lockfiles and can hang or exhaust memory inside a small container. Serializing conversions with `threading.Lock`, isolated `-env:UserInstallation` profiles, and a 60-second timeout ensures stability and cleanly falls back to ReportLab on timeout or error.

**Q9: What happens if a professor refreshes the page or waits 25 hours to re-download?**
The backend runs on ephemeral cloud storage (Render), and `cleanup.py` deletes generated files older than 24 hours on startup and hourly to protect disk space. On the client, the last result is cached in `sessionStorage` for the current browser tab, while long-term archival is handled by downloading the Excel and PDF files.

**Q10: How did you verify accuracy beyond your own developer machine?**
We maintain golden JSON benchmarks (`golden_3csesyll.json` and `golden_34cscommsyll.json`), 64 passing backend `pytest` tests, 22 passing frontend Vitest tests, and manual peer-verification PRs in `docs/verification/`—with 6th semester verified by Shubhashree V S (`PR #2`) and 7th semester verified by Vanitha O (`PR #1`).
