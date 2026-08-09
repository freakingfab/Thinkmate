/** React Query hooks for child profiles. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { createChild, listChildren, selectChild } from "@/api/children";
import type {
  ChildProfile,
  ChildSession,
  CreateChildProfileRequest,
} from "@/api/types";
import { useAuth } from "@/auth";
import { queryKeys } from "@/hooks/queryKeys";

/** List the current parent's child profiles (enabled only when signed in). */
export function useChildren() {
  const { isParentAuthenticated } = useAuth();
  return useQuery<ChildProfile[]>({
    queryKey: queryKeys.children,
    queryFn: listChildren,
    enabled: isParentAuthenticated,
  });
}

/** Create a child profile and refresh the list. */
export function useCreateChild() {
  const queryClient = useQueryClient();
  return useMutation<ChildProfile, Error, CreateChildProfileRequest>({
    mutationFn: createChild,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.children });
    },
  });
}

/** Select a child profile, starting a child session and persisting it. */
export function useSelectChild() {
  const { setChildSession } = useAuth();
  return useMutation<ChildSession, Error, string>({
    mutationFn: selectChild,
    onSuccess: (session) => setChildSession(session),
  });
}
