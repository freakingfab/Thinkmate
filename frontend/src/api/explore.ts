/** Explore-mode endpoint: the child asks a free-form question. */

import { http } from "@/api/client";
import type { ExploreRequest, ExploreResponse } from "@/api/types";

/** POST /api/explore — route a child question through the AI Module. */
export function explore(body: ExploreRequest): Promise<ExploreResponse> {
  return http.post<ExploreResponse>("/api/explore", body);
}
