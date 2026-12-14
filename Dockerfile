# ==============================================================================
# Multi-Stage Dockerfile for LibreReq
# Stage 1: Build the React + Vite frontend
# Stage 2: Production Python 3.11-slim runtime with LibreOffice & Fonts
# ==============================================================================

# --- Stage 1: Build Frontend ---
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./
RUN npm run build

# --- Stage 2: Production Python Runtime ---
FROM python:3.11-slim

# Prevent Python from writing .pyc and buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000
ENV FRONTEND_DIST=/app/frontend/dist
ENV STORAGE_DIR=/app/backend/storage

# Install LibreOffice Calc, Calibri-compatible fonts (Carlito/Caladea), and clean up apt cache
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-calc \
    fontconfig \
    fonts-crosextra-carlito \
    fonts-crosextra-caladea \
    fonts-liberation \
    fonts-dejavu-core \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/*

# Verify Calibri maps to Carlito so Excel column widths match Windows LibreOffice/Excel
RUN fc-match Calibri && fc-match Calibri | grep -qi "carlito"

WORKDIR /app

# Install Python backend dependencies
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

# Copy backend code, templates, and samples
COPY backend/ ./backend/

# Copy built frontend assets from Stage 1
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Ensure storage directory exists
RUN mkdir -p /app/backend/storage

EXPOSE 8000

# Run FastAPI with uvicorn listening on the dynamically assigned $PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --app-dir backend"]
