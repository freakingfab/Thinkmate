/** React Query hooks for parent auth. Thin wrappers over the parents API. */

import { useMutation } from "@tanstack/react-query";

import { loginParent, registerParent } from "@/api/parents";
import type {
  AuthToken,
  LoginRequest,
  ParentAccount,
  RegisterParentRequest,
} from "@/api/types";
import { useAuth } from "@/auth";

/** Register a new parent account. Does not sign in (caller logs in after). */
export function useRegisterParent() {
  return useMutation<ParentAccount, Error, RegisterParentRequest>({
    mutationFn: registerParent,
  });
}

/** Log in a parent and persist the returned token in auth state. */
export function useLogin() {
  const { setParentToken } = useAuth();
  return useMutation<AuthToken, Error, LoginRequest>({
    mutationFn: loginParent,
    onSuccess: (token) => setParentToken(token),
  });
}
