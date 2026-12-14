# Deploying LibreReq: Vercel Frontend + Render Docker Backend

This guide walks through deploying LibreReq in split mode:
- **Frontend (React + Vite):** hosted on **Vercel**
- **Backend (FastAPI + LibreOffice Docker):** hosted on **Render**

Local single-service mode (FastAPI serving `frontend/dist` with no environment variables) continues to work unchanged.

---

## Step 1: Deploy the Backend on Render

1. Sign in to [Render](https://render.com) and click **New +** -> **Web Service** (or **Blueprint** using `render.yaml`).
2. Connect your GitHub repository (`LibreReq`) and select the branch you want to deploy.
3. Choose **Docker** as the runtime (`Dockerfile` at the repository root).
4. Set the **Health Check Path** to `/health`.
5. Add the environment variables from `backend/.env.example`:
   - `PORT=8000`
   - `CLASS_STRENGTH=180`
   - `MAX_UPLOAD_MB=20`
   - `WATERMARK_TEXT=K.S. INSTITUTE OF TECHNOLOGY`
   - `WATERMARK_ENABLED_DEFAULT=true`
   - `STORAGE_DIR=/app/backend/storage`
   - Leave `ALLOWED_ORIGINS` blank for now (you will set it in Step 3 after Vercel gives you a URL).
6. Click **Create Web Service** and wait for the Docker build to finish.
7. Copy your Render service URL, for example:
   `https://librereq-api.onrender.com`

---

## Step 2: Deploy the Frontend on Vercel

1. Sign in to [Vercel](https://vercel.com) and click **Add New...** -> **Project**.
2. Import your GitHub repository (`LibreReq`).
3. Under **Root Directory**, click **Edit** and select `frontend`.
4. Confirm the build settings (Vercel reads `frontend/vercel.json` automatically):
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
5. Open **Environment Variables** and add:
   - **Name:** `VITE_API_BASE_URL`
   - **Value:** your Render URL from Step 1 **without a trailing slash** (e.g. `https://librereq-api.onrender.com`)
6. Click **Deploy**.
7. Copy your live Vercel URL, for example:
   `https://librereq.vercel.app`

---

## Step 3: Set `ALLOWED_ORIGINS` on Render and Redeploy

1. Return to your Render Web Service -> **Environment**.
2. Set `ALLOWED_ORIGINS` to your exact Vercel URL (no trailing slash):
   ```text
   ALLOWED_ORIGINS=https://librereq.vercel.app
   ```
   *(If you have multiple frontend URLs, such as a preview domain, separate them with commas: `https://librereq.vercel.app,https://librereq-preview.vercel.app`.)*
3. Save changes and trigger **Manual Deploy** -> **Deploy latest commit** (or allow Render's automatic redeploy to finish).

---

## Step 4: Verification Checklist

Run through these checks on your live Vercel URL:

- [ ] **Health endpoint:** Open `https://<your-render-url>/health` in a browser and confirm `{"status":"ok","libreoffice":true,"templates":["ksit_books_indent.json"]}`.
- [ ] **Upload:** Open `https://<your-vercel-url>`, upload `backend/samples/3csesyll.pdf`, and confirm it reaches the **Books Indent is ready** screen.
- [ ] **Excel download:** Click **Download Excel (.xlsx)** and confirm the `.xlsx` file downloads and opens cleanly.
- [ ] **PDF download & watermark switch:** Download the PDF with **KSIT watermark on the PDF** set to **On**, then toggle it **Off** and download again to confirm both work.
- [ ] **Phone layout:** Open the Vercel URL on a phone (or 360 px browser width) and confirm there is no horizontal scrolling and the upload card is visible immediately.

---

## Step 5: Troubleshooting

- **CORS error in browser console:**
  - Verify `ALLOWED_ORIGINS` on Render matches your Vercel URL **exactly** (including `https://`, with no trailing `/`).
  - Remember to redeploy Render after editing `ALLOWED_ORIGINS`.
- **404 Not Found on page refresh (Vercel):**
  - Confirm `Root Directory` in Vercel Project Settings is set to `frontend`, so `frontend/vercel.json` rewrites non-file routes to `/index.html`.
- **Slow first request / waking-up notice:**
  - Render's free tier spins down after inactivity. On app load, LibreReq calls `/health` in the background and shows `"The server is waking up. The first upload can take up to a minute."` if it takes longer than 5 seconds.
- **PDF falls back to ReportLab:**
  - Check `/health` to verify `"libreoffice": true`. If LibreOffice is unavailable or times out (60 s limit), LibreReq falls back to ReportLab and displays `"This PDF uses the simple layout, so it may differ a little from the Excel."`
- **Wrong `VITE_API_BASE_URL` after changing env vars:**
  - Vite bakes `VITE_*` environment variables into the JavaScript bundle **at build time**. After changing `VITE_API_BASE_URL` in Vercel, you must trigger a **Redeploy** (with build cache cleared if needed).

---

## Trying the Vercel Container Runtime (Beta) for the Backend

Vercel also offers a container runtime (beta) that can run Docker workloads directly on Vercel instead of Render. Because this feature is in beta, **check current docs** on Vercel for supported regions, memory limits, execution timeouts, and filesystem persistence before relying on it for LibreOffice PDF conversion.
