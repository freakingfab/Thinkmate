/**
 * Base HTTP client for the ThinkMate backend.
 *
 * Responsibilities, kept in this one place:
 *  - prepend the configured API base URL to every request path,
 *  - inject the parent bearer token (when present) into the Authorization
 *    header, unless the caller opts out (auth == false) for register/login,
 *  - JSON-encode request bodies and parse JSON responses,
 *  - normalise backend/network errors into a typed `ApiError`.
 *
 * Auth token handling lives in `src/auth`; this module only *reads* the token
 * via an injectable getter so it never imports React or storage directly.
 */

import { config } from "@/config";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(message: string, status: number, detail: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }

  /** True when the request failed authentication/authorization. */
  get isAuthError(): boolean {
    return this.status === 401 || this.status === 403;
  }
}

/**
 * Returns the current parent bearer token, or null when signed out.
 *
 * Defaults to reading the persisted token from localStorage so the client
 * works even before the AuthProvider mounts. `AuthProvider` overrides this via
 * `setTokenGetter` to serve the in-memory token first.
 */
let tokenGetter: () => string | null = () => {
  try {
    return localStorage.getItem(config.parentTokenStorageKey);
  } catch {
    return null;
  }
};

/** Allows the auth layer to supply the live token source. */
export function setTokenGetter(getter: () => string | null): void {
  tokenGetter = getter;
}

export interface RequestOptions {
  /** Query string params; undefined/null values are skipped. */
  query?: Record<string, string | number | boolean | undefined | null>;
  /** Set false to skip the Authorization header (register/login). */
  auth?: boolean;
  /** Passed through to fetch (e.g. AbortSignal). */
  signal?: AbortSignal;
}

function buildUrl(
  path: string,
  query?: RequestOptions["query"],
): string {
  const base = `${config.apiBaseUrl}${path}`;
  if (!query) return base;

  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null) {
      params.append(key, String(value));
    }
  }
  const qs = params.toString();
  return qs ? `${base}?${qs}` : base;
}

async function parseError(response: Response): Promise<never> {
  let detail: unknown = null;
  let message = `Request failed with status ${response.status}`;
  try {
    const body = await response.json();
    detail = body;
    // FastAPI error bodies conventionally use `detail`.
    if (body && typeof body === "object" && "detail" in body) {
      const d = (body as { detail: unknown }).detail;
      if (typeof d === "string") message = d;
    }
  } catch {
    // Non-JSON error body; keep the default message.
  }
  throw new ApiError(message, response.status, detail);
}

async function request<TResponse>(
  method: string,
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<TResponse> {
  const { query, auth = true, signal } = options;

  const headers: Record<string, string> = {};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (auth) {
    const token = tokenGetter();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (cause) {
    throw new ApiError(
      "Network error — could not reach the ThinkMate server.",
      0,
      cause,
    );
  }

  if (!response.ok) {
    await parseError(response);
  }

  // 204 No Content and empty bodies parse to undefined.
  if (response.status === 204) {
    return undefined as TResponse;
  }
  const text = await response.text();
  if (!text) return undefined as TResponse;
  return JSON.parse(text) as TResponse;
}

/** Thin verb helpers used by the per-resource API modules. */
export const http = {
  get: <T>(path: string, options?: RequestOptions) =>
    request<T>("GET", path, undefined, options),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("POST", path, body, options),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("PUT", path, body, options),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("PATCH", path, body, options),
  delete: <T>(path: string, options?: RequestOptions) =>
    request<T>("DELETE", path, undefined, options),
};
