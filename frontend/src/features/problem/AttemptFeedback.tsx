/**
 * Non-shaming feedback shown after an attempt (Req 15.1, 15.2). Thin wrapper
 * over the shared `FeedbackMessage` so every attempt outcome is phrased with
 * the same kind, encouraging tone. Incorrect attempts never say "wrong" — they
 * invite the child to look at it another way.
 */

import { FeedbackMessage } from "@/components";
import { AttemptEvaluation } from "@/api/types";

export interface AttemptFeedbackProps {
  evaluation: AttemptEvaluation;
  /** Optional override copy (e.g. a friendlier message from the backend). */
  message?: string;
}

export function AttemptFeedback({ evaluation, message }: AttemptFeedbackProps) {
  return <FeedbackMessage evaluation={evaluation} message={message} />;
}
