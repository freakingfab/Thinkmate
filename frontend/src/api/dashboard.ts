/** Parent dashboard endpoint (parent-authenticated). */

import { http } from "@/api/client";
import type { DashboardResponse } from "@/api/types";

/**
 * GET /api/parents/{parentId}/dashboard — aggregate learning-behavior view.
 *
 * When `childId` is provided the dashboard is scoped to that single child;
 * otherwise it aggregates all of the parent's children.
 */
export function getDashboard(
  parentId: string,
  childId?: string,
): Promise<DashboardResponse> {
  return http.get<DashboardResponse>(`/api/parents/${parentId}/dashboard`, {
    query: { child_id: childId },
  });
}
