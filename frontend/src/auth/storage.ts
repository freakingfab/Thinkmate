/**
 * Persistence helpers for the parent token and the active child session.
 *
 * Kept tiny and framework-free so both the API client and the React context can
 * share a single source of truth for *where* auth state lives. All access is
 * guarded because localStorage can throw (private mode, disabled storage).
 */

import { config } from "@/config";
import type { AuthToken, ChildSession } from "@/api/types";

export function loadParentToken(): AuthToken | null {
  try {
    const raw = localStorage.getItem(config.parentTokenStorageKey);
    return raw ? (JSON.parse(raw) as AuthToken) : null;
  } catch {
    return null;
  }
}

export function saveParentToken(token: AuthToken | null): void {
  try {
    if (token) {
      localStorage.setItem(config.parentTokenStorageKey, JSON.stringify(token));
    } else {
      localStorage.removeItem(config.parentTokenStorageKey);
    }
  } catch {
    // Storage unavailable — auth simply won't persist across reloads.
  }
}

export function loadChildSession(): ChildSession | null {
  try {
    const raw = localStorage.getItem(config.childSessionStorageKey);
    return raw ? (JSON.parse(raw) as ChildSession) : null;
  } catch {
    return null;
  }
}

export function saveChildSession(session: ChildSession | null): void {
  try {
    if (session) {
      localStorage.setItem(
        config.childSessionStorageKey,
        JSON.stringify(session),
      );
    } else {
      localStorage.removeItem(config.childSessionStorageKey);
    }
  } catch {
    // Storage unavailable — child session won't persist across reloads.
  }
}
