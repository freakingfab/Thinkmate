/** Child profile endpoints (all parent-authenticated). */

import { http } from "@/api/client";
import type {
  ChildProfile,
  ChildSession,
  CreateChildProfileRequest,
} from "@/api/types";

/** POST /api/children — create a child profile under the current parent. */
export function createChild(
  body: CreateChildProfileRequest,
): Promise<ChildProfile> {
  return http.post<ChildProfile>("/api/children", body);
}

/** GET /api/children — list the current parent's child profiles. */
export function listChildren(): Promise<ChildProfile[]> {
  return http.get<ChildProfile[]>("/api/children");
}

/** POST /api/children/{id}/select — start a child session (no child password). */
export function selectChild(childId: string): Promise<ChildSession> {
  return http.post<ChildSession>(`/api/children/${childId}/select`);
}
