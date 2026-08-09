/** Parent account endpoints: register, login, dashboard lives in dashboard.ts. */

import { http } from "@/api/client";
import type {
  AuthToken,
  LoginRequest,
  ParentAccount,
  RegisterParentRequest,
} from "@/api/types";

/** POST /api/parents — register a new parent account (no auth). */
export function registerParent(
  body: RegisterParentRequest,
): Promise<ParentAccount> {
  return http.post<ParentAccount>("/api/parents", body, { auth: false });
}

/** POST /api/parents/login — exchange credentials for a bearer token (no auth). */
export function loginParent(body: LoginRequest): Promise<AuthToken> {
  return http.post<AuthToken>("/api/parents/login", body, { auth: false });
}
