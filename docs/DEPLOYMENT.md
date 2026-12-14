# LibreReq Deployment & Operational Guide

Welcome to the **LibreReq Deployment Guide**! This document explains how to run LibreReq locally for development, build and run it with Docker, deploy it as a unified single-service web application on Render or Railway, and troubleshoot common hosting issues.

---

## 1. Running Locally (Development Mode)

LibreReq is composed of a FastAPI backend and a React + Vite frontend.

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- (Optional) LibreOffice installed on your host machine for pixel-perfect Excel-to-PDF conversion.

### A. Start Backend (Terminal 1)
```bash
# 1. Navigate to project root
cd LibreReq

# 2. (Optional) Create and activate a Python virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 3. Install Python dependencies
pip install -r backend/requirements.txt

# 4. Start the FastAPI server on port 8000
uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir backend --reload
```
- API Docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### B. Start Frontend (Terminal 2)
```bash
# 1. Navigate to frontend directory
cd LibreReq/frontend

# 2. Install Node dependencies
npm install

# 3. Start Vite dev server with proxy enabled
npm run dev
```
- Open `http://localhost:3000` in your browser. All `/api` requests are automatically proxied to `http://localhost:8000`.

---

## 2. Running as a Unified Single Service (Production Mode)

In production, FastAPI serves the built frontend bundle (`frontend/dist`) directly at `/`. No proxy or CORS configuration is needed.

```bash
# 1. Build the React frontend
cd LibreReq/frontend
npm install
npm run build

# 2. Start the FastAPI server from the project root
cd ..
uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir backend
```
- Open `http://localhost:8000` to interact with the full production application.

---

## 3. Docker Deployment

LibreReq uses a multi-stage `Dockerfile`:
- **Stage 1**: Node.js builds the React app into `frontend/dist`.
- **Stage 2**: `python:3.11-slim` installs LibreOffice, fonts, Python libraries, copies the built frontend, and starts Uvicorn on `$PORT`.

### Build the Docker Image
```bash
docker build -t librereq:latest .
```

> **Font Requirements for Linux Containers:** Excel column widths are calculated from the workbook's default `Calibri 11` metrics. The `Dockerfile` installs `fonts-crosextra-carlito` (Calibri-compatible metrics), `fonts-crosextra-caladea`, `fonts-liberation`, and `fonts-dejavu-core`, runs `fc-cache -f`, and verifies `fc-match Calibri` resolves to Carlito during build. Without Carlito, LibreOffice substitutes wider fonts and can split the rightmost columns onto extra pages.
>
> To verify fonts inside a running container:
> ```bash
> docker exec librereq-app fc-match Calibri
> # Expected: Carlito-Regular.ttf: "Carlito" "Regular"
> ```

### Run the Docker Container
```bash
docker run -d \
  -p 8000:8000 \
  -e PORT=8000 \
  -e WATERMARK_TEXT="K.S. INSTITUTE OF TECHNOLOGY" \
  -e WATERMARK_ENABLED_DEFAULT=true \
  --name librereq-app \
  librereq:latest
```
Visit `http://localhost:8000` to access the application.

---

## 4. Deploying to Render

Render supports automated Docker deployments using the included `render.yaml` blueprint.

### Steps:
1. Push your repository to GitHub.
2. Sign in to [Render](https://render.com/).
3. Click **New +** → **Blueprint**.
4. Select your `LibreReq` repository.
5. Render detects `render.yaml` automatically and configures the web service.
6. Click **Apply**. Render will build the Docker container and deploy the app with an assigned HTTPS URL (e.g., `https://librereq.onrender.com`).

---

## 5. Environment Variables Reference

Configure these in your hosting dashboard or in a `backend/.env` file:

| Variable | Default Value | Description |
|---|---|---|
| `PORT` | `8000` | Port for the Uvicorn web server to listen on |
| `CLASS_STRENGTH` | `180` | Number of students for KSIT course sections |
| `MAX_UPLOAD_MB` | `20` | Maximum uploaded syllabus PDF file size in MB |
| `COPIES_TEXT` | *(empty)* | Default copies requested for textbooks |
| `COPIES_REFERENCE`| *(empty)* | Default copies requested for reference books |
| `STORAGE_DIR` | `backend/storage` | Folder storing generated Excel and PDF indents |
| `WATERMARK_TEXT` | `K.S. INSTITUTE OF TECHNOLOGY` | Diagonal watermark text on downloaded PDFs |
| `WATERMARK_ENABLED_DEFAULT` | `true` | Whether watermark is ON by default on the UI switch |
| `DEPARTMENT_NAME` | `Computer Science & Engineering` | Department printed on row 4 of the indent |
| `FRONTEND_DIST` | `frontend/dist` | Path to the built production frontend assets |

---

## 6. Health & Readiness Verification

To check if the service and LibreOffice are running properly, call `GET /health`:

```bash
curl http://localhost:8000/health
```

**Expected JSON Response:**
```json
{
  "status": "ok",
  "libreoffice": true,
  "templates": ["ksit_books_indent.json"]
}
```

- If `"libreoffice": true`, LibreOffice is detected and will be used for pixel-perfect PDF rendering.
- If `"libreoffice": false`, ReportLab fallback will be used automatically.

### PDF Layout Verification (`pdf_layout`)
`POST /api/process` returns both `"pdf_method"` (`"libreoffice"` or `"reportlab"`) and `"pdf_layout"` (`"normal"` or `"fit_width"`):
- `"normal"`: All 11 columns fit across one A4 landscape page width (`841.9 x 595.3` pt) at `90%` scale.
- `"fit_width"`: Safety-net fallback triggered if page 1 is missing `"Sl"` or `"Principal"`; converts a temporary workbook copy with `fitToPage=True`, `fitToWidth=1`, `fitToHeight=0` so rightmost columns never clip.

---

## 7. Troubleshooting Guide

### 1. Cold Starts on Render Free Tier
- **Symptom**: The first request after 15 minutes of inactivity takes 40–50 seconds to respond.
- **Cause**: Render spins down free tier instances after inactivity.
- **Solution**: Wait for the server to wake up. Once warmed up, subsequent extractions take 3–5 seconds.

### 2. PDF Falls Back to ReportLab (`pdf_method: "reportlab"`)
- **Symptom**: `pdf_method` in the API response or UI summary says `"reportlab"` instead of `"libreoffice"`.
- **Cause**: LibreOffice is not installed on the system, took longer than 60 seconds, or encountered an error.
- **Resolution**:
  - In Docker, verify `libreoffice-calc` is installed via `apt-get`.
  - On local machines, install LibreOffice and ensure `soffice` is on your system PATH.
  - ReportLab still produces a fully formatted, valid landscape PDF adhering to all KSIT layout rules.

### 3. Files Lost on Container Restart
- **Symptom**: Previous syllabus download links return 404 after redeploying or restarting the container.
- **Cause**: Container filesystems are ephemeral; restarted containers start with a fresh storage directory.
- **Resolution**: For persistent long-term storage across restarts, mount a persistent disk volume to `/app/backend/storage` in your Render service settings.
