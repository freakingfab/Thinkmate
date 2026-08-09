/** React Query hooks for the learning-session loop. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  getSession,
  requestNextProblem,
  startSession,
  submitAttempt,
  submitExplanation,
} from "@/api/sessions";
import type {
  AttemptResult,
  ExplanationResult,
  LearningSession,
  StartSessionRequest,
  SubmitAttemptRequest,
  SubmitExplanationRequest,
} from "@/api/types";
import { queryKeys } from "@/hooks/queryKeys";

/** Fetch and cache a single session's state. */
export function useSession(sessionId: string | undefined) {
  return useQuery<LearningSession>({
    queryKey: queryKeys.session(sessionId ?? ""),
    queryFn: () => getSession(sessionId as string),
    enabled: Boolean(sessionId),
  });
}

/** Start a new Solve/Explore/Challenge session and seed its cache entry. */
export function useStartSession() {
  const queryClient = useQueryClient();
  return useMutation<LearningSession, Error, StartSessionRequest>({
    mutationFn: startSession,
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.session(session.id), session);
    },
  });
}

/** Submit an attempt for a session; invalidates the session so state refreshes. */
export function useSubmitAttempt(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation<AttemptResult, Error, SubmitAttemptRequest>({
    mutationFn: (body) => submitAttempt(sessionId, body),
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: queryKeys.session(sessionId),
      });
    },
  });
}

/** Submit an explanation of the child's reasoning after a correct answer. */
export function useSubmitExplanation(sessionId: string) {
  return useMutation<ExplanationResult, Error, SubmitExplanationRequest>({
    mutationFn: (body) => submitExplanation(sessionId, body),
  });
}

/** Request the next, slightly-harder problem and seed its cache entry. */
export function useNextProblem() {
  const queryClient = useQueryClient();
  return useMutation<LearningSession, Error, string>({
    mutationFn: (sessionId) => requestNextProblem(sessionId),
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.session(session.id), session);
    },
  });
}
