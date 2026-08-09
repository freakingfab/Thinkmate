/** React Query hook for Explore mode. */

import { useMutation } from "@tanstack/react-query";

import { explore } from "@/api/explore";
import type { ExploreRequest, ExploreResponse } from "@/api/types";

/** Ask a free-form Explore question and receive a guided/factual/safe response. */
export function useExplore() {
  return useMutation<ExploreResponse, Error, ExploreRequest>({
    mutationFn: explore,
  });
}
