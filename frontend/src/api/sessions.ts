/** Learning session endpoints: start, fetch, attempt, explain, next. */

import { http } from "@/api/client";
import type {
  AttemptResult,
  ExplanationResult,
  LearningSession,
  StartSessionRequest,
  SubmitAttemptRequest,
  SubmitExplanationRequest,
} from "@/api/types";

/** POST /api/sessions — start a Solve/Explore/Challenge session. */
export function startSession(
  body: StartSessionRequest,
): Promise<LearningSession> {
  return http.post<LearningSession>("/api/sessions", body);
}

/** GET /api/sessions/{id} — fetch current session state. */
export function getSession(sessionId: string): Promise<LearningSession> {
  return http.get<LearningSession>(`/api/sessions/${sessionId}`);
}

/** POST /api/sessions/{id}/attempts — submit an attempt, get evaluation + hint. */
export function submitAttempt(
  sessionId: string,
  body: SubmitAttemptRequest,
): Promise<AttemptResult> {
  return http.post<AttemptResult>(`/api/sessions/${sessionId}/attempts`, body);
}

/** POST /api/sessions/{id}/explanation — submit an explanation, get feedback. */
export function submitExplanation(
  sessionId: string,
  body: SubmitExplanationRequest,
): Promise<ExplanationResult> {
  return http.post<ExplanationResult>(
    `/api/sessions/${sessionId}/explanation`,
    body,
  );
}

/** POST /api/sessions/{id}/next — get the next, slightly harder problem. */
export function requestNextProblem(
  sessionId: string,
): Promise<LearningSession> {
  return http.post<LearningSession>(`/api/sessions/${sessionId}/next`);
}
