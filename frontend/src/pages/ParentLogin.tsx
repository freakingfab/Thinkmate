/**
 * Parent login + optional registration.
 *
 * A parent signs in with email + password; on success the issued token is
 * stored in the auth context (via `useLogin`) and we navigate to the dashboard.
 * Invalid credentials surface a clear, friendly error (from `ApiError`). Parents
 * without an account can register inline (`useRegisterParent`), after which we
 * log them in automatically.
 */

import { useState } from "react";
import type { FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { ApiError } from "@/api/client";
import { Button, Callout, Card, PageShell, TextInput } from "@/components";
import { useAuth } from "@/auth";
import { useLogin, useRegisterParent } from "@/hooks/useParents";
import { routes } from "@/routes";

type Mode = "login" | "register";

/** Turns any thrown error into a warm, parent-appropriate message. */
function friendlyError(error: unknown, mode: Mode): string {
  if (error instanceof ApiError) {
    if (error.status === 0) {
      return "We couldn't reach ThinkMate. Check your connection and try again.";
    }
    if (mode === "login" && error.isAuthError) {
      return "That email and password don't match. Please try again.";
    }
    // Registration conflicts and validation come back with a helpful detail.
    if (error.message) return error.message;
  }
  return "Something went wrong. Please try again in a moment.";
}

export function ParentLogin() {
  const navigate = useNavigate();
  const { isParentAuthenticated } = useAuth();
  const login = useLogin();
  const register = useRegisterParent();

  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  // Already signed in — go straight to the dashboard.
  if (isParentAuthenticated) {
    return <Navigate to={routes.dashboard} replace />;
  }

  const busy = login.isPending || register.isPending;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    try {
      if (mode === "register") {
        await register.mutateAsync({ email, password });
      }
      // Both flows end with a login so the auth token is stored.
      await login.mutateAsync({ email, password });
      // Land on profile management first — a parent needs at least one child
      // profile before the child flow works, and returning parents can jump to
      // the dashboard from there.
      navigate(routes.children, { replace: true });
    } catch (err) {
      setError(friendlyError(err, mode));
    }
  }

  const isRegister = mode === "register";

  return (
    <PageShell
      title="Grown-up sign in"
      subtitle="Manage profiles and see how learning is going."
    >
      <Card animated className="space-y-4">
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <TextInput
            label="Email"
            type="email"
            name="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <TextInput
            label="Password"
            type="password"
            name="password"
            autoComplete={isRegister ? "new-password" : "current-password"}
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          {error && (
            <div role="alert">
              <Callout tone="warning">{error}</Callout>
            </div>
          )}

          <Button type="submit" fullWidth loading={busy}>
            {isRegister ? "Create account" : "Sign in"}
          </Button>
        </form>

        <div className="text-center text-sm text-slate-500">
          {isRegister ? "Already have an account?" : "New to ThinkMate?"}{" "}
          <button
            type="button"
            className="font-semibold text-brand-600 hover:underline"
            onClick={() => {
              setMode(isRegister ? "login" : "register");
              setError(null);
            }}
          >
            {isRegister ? "Sign in" : "Create one"}
          </button>
        </div>
      </Card>
    </PageShell>
  );
}
