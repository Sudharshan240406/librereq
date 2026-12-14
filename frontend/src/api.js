/**
 * API base URL helper for LibreReq.
 * Uses VITE_API_BASE_URL when built for split deployment (e.g. Vercel -> Render),
 * or falls back to "" (same origin) for local / single-service mode.
 */
export function normalizeBaseUrl(rawBase) {
  if (!rawBase || typeof rawBase !== 'string') {
    return '';
  }
  return rawBase.trim().replace(/\/+$/, '');
}

export function getApiBaseUrl() {
  return normalizeBaseUrl(import.meta.env?.VITE_API_BASE_URL || '');
}

export function apiUrl(path, baseOverride) {
  const base = baseOverride !== undefined ? normalizeBaseUrl(baseOverride) : getApiBaseUrl();
  if (!path) {
    return base || '/';
  }
  if (/^https?:\/\//i.test(path)) {
    return path;
  }
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  return `${base}${normalizedPath}`;
}
