/**
 * NEXT_PUBLIC_API_URL is only needed when the API lives on a different
 * origin than the frontend (local dev: frontend on :3000, API on :8000).
 * In the single-EC2 production deployment, nginx reverse-proxies /api/
 * and /ws/ on the *same* origin as the frontend, so there's nothing to
 * configure — the browser's own origin is the right base URL. This also
 * means the frontend image never needs rebuilding just because a domain
 * changed.
 */
export function resolveApiUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (typeof window !== "undefined") return window.location.origin;
  return "http://localhost:8000";
}
