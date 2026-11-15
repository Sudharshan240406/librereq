# LibreReq — Professor's Quick User Guide

Welcome to **LibreReq**! This web application automates the generation of the official **KSIT Books Indent Form** directly from your Visvesvaraya Technological University (VTU) syllabus PDF.

---

## 3 Simple Steps to Generate Your Books Indent

### Step 1: Open the Application
Open your web browser (on your laptop, desktop, or smartphone) and go to the LibreReq web address (e.g., `http://localhost:8000` or your college link). No username, password, or account login is required.

### Step 2: Upload Your VTU Syllabus PDF
- Click the **"Choose PDF"** button or drag-and-drop your official VTU syllabus file into the dashed box.
- The system accepts syllabus PDF files up to **20 MB**.
- *Note:* Ensure the syllabus contains digital text. Scanned photo PDFs are not supported.

### Step 3: Download Your Books Indent
Once uploaded, LibreReq automatically reads each course, identifies textbooks and reference books, and formats the indent. In seconds, you will see the **Result Screen**:

1. **Summary Overview**:
   - Displays the detected **Semester**, number of **Courses Extracted**, and **Total Books**.
2. **Download Excel**:
   - Click **"📊 Download Excel"** to download the official KSIT `.xlsx` spreadsheet, pre-formatted with all course textbooks and reference books in syllabus order.
3. **Download PDF**:
   - Click **"📑 Download PDF"** to download the official KSIT printable `.pdf` indent with title headers and signature approval blocks.
4. **Watermark Switch**:
   - By default, the **"KSIT watermark on PDF"** switch is **ON**, applying a light grey diagonal college watermark behind the table.
   - If you need a clean, unwatermarked PDF, toggle the switch to **OFF** before clicking "Download PDF". The browser remembers your preference.
5. **Warnings (if any)**:
   - If VTU course code misalignments (e.g., `BAI515A` normalized to `BCS515A`) were resolved, a calm yellow box lists them for your verification.
6. **Book Preview**:
   - Click **"Show Extracted Books Preview"** to inspect the extracted titles, authors, publishers, and editions on-screen before downloading.
7. **Process Another Syllabus**:
   - Click **"Process another syllabus"** at any time to return to the upload screen for your next department syllabus.

---

## Need Assistance?
- If you see an error notice, check that the uploaded file is an official digital VTU syllabus PDF.
- For technical support or template adjustments, contact the KSIT Computer Science & Engineering department technical team.
