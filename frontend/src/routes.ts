/** Central route path definitions, so links and the router stay in sync. */

export const routes = {
  home: "/",
  login: "/parent/login",
  dashboard: "/parent/dashboard",
  children: "/parent/children",
  problem: "/session/:sessionId",
  success: "/session/:sessionId/success",
} as const;

/** Build a concrete session problem path. */
export function problemPath(sessionId: string): string {
  return `/session/${sessionId}`;
}

/** Build a concrete session success path. */
export function successPath(sessionId: string): string {
  return `/session/${sessionId}/success`;
}
