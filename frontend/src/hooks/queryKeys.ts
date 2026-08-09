/** Centralised React Query cache keys, so invalidation stays consistent. */

export const queryKeys = {
  children: ["children"] as const,
  session: (sessionId: string) => ["session", sessionId] as const,
  dashboard: (parentId: string, childId?: string) =>
    ["dashboard", parentId, childId ?? "all"] as const,
};
