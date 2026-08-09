/** React Query hook for the parent dashboard. */

import { useQuery } from "@tanstack/react-query";

import { getDashboard } from "@/api/dashboard";
import type { DashboardResponse } from "@/api/types";
import { queryKeys } from "@/hooks/queryKeys";

/**
 * Fetch the parent dashboard. Enabled only when a parentId is known; optionally
 * scoped to a single child.
 */
export function useDashboard(parentId: string | undefined, childId?: string) {
  return useQuery<DashboardResponse>({
    queryKey: queryKeys.dashboard(parentId ?? "", childId),
    queryFn: () => getDashboard(parentId as string, childId),
    enabled: Boolean(parentId),
  });
}
