/**
 * App-wide runtime configuration.
 *
 * The API base URL defaults to the local backend origin. In dev, Vite proxies
 * `/api` and `/ai` to the backend (see vite.config.ts), so using a relative
 * base ("") keeps the SPA same-origin with the API. Set `VITE_API_BASE_URL`
 * to point at an absolute backend origin (e.g. a deployed gateway) when needed.
 */

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL;

export const config = {
  /**
   * Base URL prepended to every API request path.
   *
   * - Empty string (default): relative requests hit the same origin, which the
   *   Vite dev proxy forwards to the backend at http://127.0.0.1:8000.
   * - Absolute URL (via VITE_API_BASE_URL): used verbatim, e.g. when the SPA is
   *   served from a different origin than the backend.
   */
  apiBaseUrl: (rawBaseUrl ?? "").replace(/\/$/, ""),

  /** localStorage key under which the parent bearer token is persisted. */
  parentTokenStorageKey: "thinkmate.parent.token",

  /** localStorage key under which the active child session is persisted. */
  childSessionStorageKey: "thinkmate.child.session",
} as const;

/** Default backend origin, documented for reference and local tooling. */
export const DEFAULT_BACKEND_ORIGIN = "http://127.0.0.1:8000";
