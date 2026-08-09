/**
 * Owns all auth state for the app: the parent bearer token and the active child
 * session. It persists both to localStorage and wires the API client's token
 * getter so every request automatically carries the current parent token.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { setTokenGetter } from "@/api/client";
import type { AuthToken, ChildSession } from "@/api/types";
import { AuthContext } from "@/auth/context";
import type { AuthContextValue } from "@/auth/context";
import {
  loadChildSession,
  loadParentToken,
  saveChildSession,
  saveParentToken,
} from "@/auth/storage";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [parentToken, setParentTokenState] = useState<AuthToken | null>(
    loadParentToken,
  );
  const [childSession, setChildSessionState] = useState<ChildSession | null>(
    loadChildSession,
  );

  // Serve the live in-memory token to the API client. Registered once; reads
  // the latest token via the ref-like closure on `parentToken`.
  useEffect(() => {
    setTokenGetter(() => parentToken?.access_token ?? null);
  }, [parentToken]);

  const setParentToken = useCallback((token: AuthToken) => {
    saveParentToken(token);
    setParentTokenState(token);
  }, []);

  const setChildSession = useCallback((session: ChildSession | null) => {
    saveChildSession(session);
    setChildSessionState(session);
  }, []);

  const clearChildSession = useCallback(() => {
    saveChildSession(null);
    setChildSessionState(null);
  }, []);

  const signOut = useCallback(() => {
    saveParentToken(null);
    saveChildSession(null);
    setParentTokenState(null);
    setChildSessionState(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      parentToken,
      childSession,
      isParentAuthenticated: parentToken !== null,
      hasChildSession: childSession !== null,
      setParentToken,
      setChildSession,
      clearChildSession,
      signOut,
    }),
    [
      parentToken,
      childSession,
      setParentToken,
      setChildSession,
      clearChildSession,
      signOut,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
