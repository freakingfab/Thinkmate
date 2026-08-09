/**
 * Auth context shape and the React context object.
 *
 * Split from the provider component so the context value type is easy to import
 * and so fast-refresh stays happy (a file exporting only components vs. a file
 * exporting context/hooks).
 */

import { createContext } from "react";
import type { AuthToken, ChildSession } from "@/api/types";

export interface AuthContextValue {
  /** The current parent bearer token, or null when signed out. */
  parentToken: AuthToken | null;
  /** The active child session (profile selection), or null. */
  childSession: ChildSession | null;

  /** True when a parent is signed in. */
  isParentAuthenticated: boolean;
  /** True when a child profile is currently selected. */
  hasChildSession: boolean;

  /** Persist a freshly issued parent token (after login). */
  setParentToken: (token: AuthToken) => void;
  /** Persist the selected child session (after profile select). */
  setChildSession: (session: ChildSession | null) => void;

  /** Clear the child session only (return to profile picker). */
  clearChildSession: () => void;
  /** Clear all auth state (full sign-out). */
  signOut: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
