# LibreReq — User Guide

LibreReq generates the official K.S. Institute of Technology (KSIT) Library Book Indent spreadsheet and printable PDF from an approved Visvesvaraya Technological University (VTU) syllabus PDF.

The interface pairs a KSIT navy brand panel (official KSIT logo badge, three-step guide, and decorative bookshelf) with a calm paper-coloured working area, using self-hosted typography (Source Serif 4 and Source Sans 3) and zero external network requests.

---

## Overview of the Four States

### 1. Upload View

On desktop screens (960 px and wider), the navy brand panel sits on the left and the working card is vertically centred on the right. On phones and tablets (below 960 px), the brand panel collapses into a compact header with three step chips ("Upload", "We read it", "Download") so the upload card starts on the first screen.

![Upload View (Desktop)](screenshots/upload-1280.png)

- **Drop Area:** "Drop the syllabus PDF here" inside the dashed brass border, "Pick a file from your computer" using **Choose PDF**.
- **Accepted Files:** `PDF only`, `Up to 20 MB`, `VTU syllabus`. Wrong file types, empty files, or oversized files show a plain-language message directly under the drop area.
- **Drag-Over Feedback:** Dragging a file over the drop area highlights it with a solid brass border and warm cream tint.

![Upload View (Mobile)](screenshots/upload-360.png)

---

### 2. Processing View

While the server extracts courses, parses bibliographic details, and builds the indent, the card displays **"Reading {file name}"** above the animated shelf loader depicting five textbooks settling onto a library shelf.

![Processing View (Desktop)](screenshots/processing-1280.png)

- **Shelf Animation:** Five books (Java, Networks, AI & ML, Algorithms, Databases) slide onto the shelf in sequence.
- **Status Rotation:** Status text cycles through four processing stages every three seconds:
  1. *Opening the PDF*
  2. *Finding the book lists*
  3. *Sorting titles and authors*
  4. *Setting the page*
- **Reduced Motion Support:** Users with `prefers-reduced-motion` enabled see a static shelf illustration and the primary status line without animation.

![Processing View (Mobile)](screenshots/processing-360.png)

![Processing View (Reduced Motion Mobile)](screenshots/processing-reduced-motion-360.png)

---

### 3. Result View

Once processing completes, the card displays a sage check badge and **"Books Indent is ready"** above three stat tiles (**Semester**, **Courses**, **Books**). If the PDF falls back to the simple ReportLab layout, a small note appears below the tiles.

![Result View (Desktop)](screenshots/result-1280.png)

- **Download Excel (.xlsx):** Navy filled button that downloads the completed indent spreadsheet matching the official KSIT layout.
- **Download PDF:** Navy outline button that downloads the printable formatted indent document with official header rows, column alignments, page numbers, and signature blocks.
- **Watermark Switch:** Sits in a cream bar below the download buttons, labelled **"KSIT watermark on the PDF"** with an **On / Off** badge. It is **On** by default and remembers your choice in the browser.
- **Warnings Box:** When entries need review (such as a normalized course code), a brass-bordered box titled **"Please check these entries"** lists them.
- **Preview Table:** Click **Show extracted books preview** to expand the grouped course and book list (rendered as stacked book rows on phones).
- **Process another syllabus:** Resets the workspace for the next syllabus PDF.

![Result View (Mobile)](screenshots/result-360.png)

---

### 4. Error View

If the server cannot process a PDF, LibreReq displays a card with a brick-red left border, the uploaded file name chip, the heading **"We couldn't process this file"**, and a plain-language explanation.

![Error View (Desktop)](screenshots/error-1280.png)

Common error cases:
- **Invalid File Type:** Select an official VTU syllabus file ending in `.pdf`.
- **Empty File:** The selected file contained 0 bytes.
- **File Too Large:** The file exceeded 20 MB.
- **Scanned PDF:** The PDF contains images without extractable digital text.
- **No Courses Found:** The document did not contain VTU course headers (title, semester, course code).

Click **Try again** to return to the upload card.

![Error View (Mobile)](screenshots/error-360.png)

---

## Technical Details & Live Deployment

- **Live Deployment:** In production, the React frontend can be hosted on **Vercel** (`VITE_API_BASE_URL`) talking to the Dockerized FastAPI backend on **Render**, or served as a single unified FastAPI service at `/` alongside `/api/process`, `/api/download/{id}/xlsx`, and `/api/download/{id}/pdf`.
- **Waking Up Render Free Tier (`/health`):** On free-tier Render instances, the backend sleeps after inactivity. Before a live demo, open `https://<your-backend>.onrender.com/health` (or wait for the app's automatic cold-start notice after 5 seconds) to wake the server so the first upload completes promptly.
- **PDF & Excel Export:** Excel (`.xlsx`) is generated via `openpyxl` from `ksit_books_indent.json`, and **LibreOffice headless** (`soffice`) converts that workbook to A4 landscape PDF (falling back automatically to ReportLab only if LibreOffice is unavailable).
- **Self-Hosted Assets:** All fonts (`@fontsource/source-serif-4` and `@fontsource/source-sans-3`), the KSIT logo (`ksit-logo.png`), and inline SVG graphics are bundled locally; no external font/UI CDNs are used.
