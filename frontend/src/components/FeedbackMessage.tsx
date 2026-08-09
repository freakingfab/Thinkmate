/**
 * Encouraging, never-shaming feedback for attempt evaluations (Req 15).
 *
 * This component is the single place the app turns an `AttemptEvaluation` into
 * child-facing words, so the tone stays consistent and kind everywhere:
 *  - CORRECT -> celebration (Req 15.2)
 *  - anything else -> warm, non-shaming encouragement to keep thinking (Req 15.1)
 *
 * There is deliberately no "wrong", "incorrect", "bad", or ✗ language. Messages
 * use age-appropriate, conversational phrasing for ages 8–12 (Req 15.3).
 */

import { AttemptEvaluation } from "@/api/types";
import { Callout } from "@/components/ChatBubble";
import { cn } from "@/lib/cn";

export interface FeedbackMessageProps {
  evaluation: AttemptEvaluation;
  /** Optional override message (e.g. from the backend) shown instead of the default. */
  message?: string;
  className?: string;
}

interface FeedbackCopy {
  tone: "success" | "info" | "warning";
  emoji: string;
  text: string;
}

/**
 * Maps each evaluation to warm, non-shaming copy. Exported so screens/tests can
 * reuse the exact tone the design calls for.
 */
export function feedbackForEvaluation(
  evaluation: AttemptEvaluation,
): FeedbackCopy {
  switch (evaluation) {
    case AttemptEvaluation.Correct:
      return {
        tone: "success",
        emoji: "🎉",
        text: "You did it! Nice thinking!",
      };
    case AttemptEvaluation.PartiallyCorrect:
      return {
        tone: "info",
        emoji: "🌱",
        text: "You're on the right track! Let's build on that.",
      };
    case AttemptEvaluation.Incorrect:
      return {
        tone: "info",
        emoji: "🤔",
        text: "Not quite yet — let's look at it another way.",
      };
    case AttemptEvaluation.Unclear:
      return {
        tone: "info",
        emoji: "💬",
        text: "Hmm, tell me a little more about your thinking.",
      };
    case AttemptEvaluation.NoAttempt:
      return {
        tone: "info",
        emoji: "✨",
        text: "That's okay! Let's figure it out together.",
      };
    default:
      return { tone: "info", emoji: "✨", text: "Let's keep going!" };
  }
}

export function FeedbackMessage({
  evaluation,
  message,
  className,
}: FeedbackMessageProps) {
  const copy = feedbackForEvaluation(evaluation);
  const isCelebration = evaluation === AttemptEvaluation.Correct;
  return (
    <Callout
      tone={copy.tone}
      className={cn(
        "flex items-center gap-3 text-lg",
        isCelebration && "animate-pop-in",
        className,
      )}
    >
      <span className="text-2xl" aria-hidden>
        {copy.emoji}
      </span>
      <span>{message ?? copy.text}</span>
    </Callout>
  );
}
