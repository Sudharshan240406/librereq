# LibreReq — User Guide

LibreReq generates the official K.S. Institute of Technology (KSIT) Library Book Indent spreadsheet and printable document from an approved Visvesvaraya Technological University (VTU) syllabus PDF.

The interface is styled as a library catalogue ledger, using self-hosted typography (Source Serif 4 and Source Sans 3), a college library palette, and quiet, human-readable notices.

---

## Overview of the Four States

### 1. Upload View (Library Return Slot)

The upload screen features an asymmetric ledger layout with the brand block in the left column and a drop tray in the main work area.

![Upload View (Desktop)](screenshots/upload-1280.png)

- **Drop Tray:** "Drag and drop the syllabus PDF here" directly into the dashed tray, or click **Choose PDF** to open the system file picker.
- **Accepted Files:** VTU syllabus, PDF only, up to 20 MB.
- **Mobile View:** On mobile screens (860 px and below), the brand block collapses into a compact single-line title with a shortened institutional strip ("KSIT · Dept. of CSE"), ensuring the working card and "Choose PDF" button remain visible on the first screen without scrolling.

![Upload View (Mobile)](screenshots/upload-360.png)

---

### 2. Processing View (Shelf Loader)

While the server extracts courses, parses bibliographic details, and formats the indent, LibreReq displays an animated shelf loader depicting five textbooks settling onto a library shelf.

![Processing View (Desktop)](screenshots/processing-1280.png)

- **Shelf Animation:** Five books (Java, Networks, AI & ML, Algorithms, Databases) slide onto the shelf in sequence.
- **Status Rotation:** Status text cycles through four processing stages every three seconds:
  1. *Opening the PDF*
  2. *Finding the book lists*
  3. *Sorting titles and authors*
  4. *Setting the page*
- **State Transition Focus:** When processing begins, the view automatically scrolls the processing card into view and moves keyboard focus to the status heading.
- **Reduced Motion Support:** Users with `prefers-reduced-motion` enabled see a static shelf illustration and the primary status line without animation.

![Processing View (Mobile)](screenshots/processing-360.png)

![Processing View (Reduced Motion Mobile)](screenshots/processing-reduced-motion-360.png)

---

### 3. Result View (Catalogue Card Summary)

Once processing completes, the catalogue summary card titled "Books Indent is ready" displays the extracted results with a thin red ledger margin line on the left. Keyboard focus automatically shifts to the heading for immediate screen-reader and keyboard navigation.

![Result View (Desktop)](screenshots/result-1280.png)

- **Summary Counts:** Displays the detected Semester, total Courses Extracted, Total Books, and PDF generation method in sentence case.
- **Verification Warnings:** When course codes are normalized according to scheme rules (such as `BAI515A` mapped to `BCS515A`), a brass-bordered notice box lists each item for departmental review.
- **Download Excel (.xlsx):** Navy filled button (`#14213d`) that downloads the completed indent spreadsheet matching the official KSIT layout, pre-filled with courses, textbooks, reference works, publisher details, editions, and purchase quantity calculations.
- **Download PDF:** Navy outline button (`#14213d`) that downloads the printable formatted indent document complete with official header rows, column alignments, page numbers, and faculty signature blocks.
- **Watermark Switch:** Located beside the PDF download button. The switch is **On** by default, applying a diagonal "K.S. INSTITUTE OF TECHNOLOGY" watermark behind the table text. Toggle to **Off** for an unwatermarked copy. Your preference is saved across browser sessions.
- **Preview Table:** Click **Show extracted books preview** to review all extracted books grouped under each course header before downloading, and **Hide extracted books preview** to collapse it.
- **Process Another Syllabus:** Click to reset the workspace and process another syllabus document.

![Result View (Mobile)](screenshots/result-360.png)

---

### 4. Error View

If a file cannot be processed, LibreReq presents a quiet notification card titled "We couldn't process this file" with a brick-red accent border and direct, plain-language guidance in sentence case explaining what occurred. The card is scrolled into view and keyboard focus is automatically placed on the heading.

![Error View (Desktop)](screenshots/error-1280.png)

Common notifications and corrective actions:
- **Invalid File Type:** Upload an official VTU syllabus file ending in `.pdf`.
- **Empty File:** The selected file contained 0 bytes. Select a valid syllabus document.
- **File Too Large:** The file exceeded 20 MB.
- **Scanned PDF:** The PDF contains images without extractable digital text. Upload an official digital VTU syllabus PDF.
- **No Courses Found:** The document did not contain VTU course headers (title, semester, course code).

Click **Try again** to return to the upload tray and select another file.

![Error View (Mobile)](screenshots/error-360.png)

---

## Technical Details

- **Single Service:** FastAPI delivers the pre-built React frontend at `/` alongside the API endpoints at `/api/process`, `/api/download/{id}/xlsx`, and `/api/download/{id}/pdf`.
- **Self-Hosted Assets:** All fonts (`@fontsource/source-serif-4` and `@fontsource/source-sans-3`) and SVG brand marks are bundled locally; no external network requests or CDNs are utilized.
- **Batch Details:** Mini project BCS586, KSIT CSE, Batch 2027_CSE_34.
