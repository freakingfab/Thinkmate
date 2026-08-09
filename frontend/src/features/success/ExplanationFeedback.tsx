/**
 * Renders the AI module's explanation feedback encouragingly (Req 8.4, 15.2).
 *
 * The backend returns an `understanding_score` alongside the feedback, but the
 * child-facing surface deliberately does NOT show it as a grade. Instead we
 * lead with the warm feedback text in a ThinkMate bubble. A gentle,
 * non-numeric "thinking" affirmation is shown as a soft badge so the child
 * feels seen without being scored.
 */

import { Card, ChatBubble } from "@/components";
import type { ExplanationResult } from "@/api/types";

export interface ExplanationFeedbackProps {
  result: ExplanationResult;
}

/**
 * Turns the raw understanding score into a gentle, non-numeric affirmation.
 * This is intentionally encouraging across the whole range — even a low score
 * is framed as "you're building understanding", never as a failure (Req 15).
 */
function affirmationFor(score: number): { emoji: string; label: string } {
  if (score >= 0.75) {
    return { emoji: "🌟", label: "Great explaining!" };
  }
  if (score >= 0.4) {
    return { emoji: "🌱", label: "Your thinking is growing!" };
  }
  return { emoji: "💡", label: "Nice start — you're figuring it out!" };
}

export function ExplanationFeedback({ result }: ExplanationFeedbackProps) {
  const affirmation = affirmationFor(result.understanding_score);

  return (
    <Card animated className="space-y-4">
      <div className="flex justify-start">
        <ChatBubble from="mate">{result.feedback}</ChatBubble>
      </div>

      <div className="flex items-center justify-center gap-2 rounded-2xl bg-grass-100 px-4 py-3 text-grass-600">
        <span className="text-2xl" aria-hidden>
          {affirmation.emoji}
        </span>
        <span className="font-semibold">{affirmation.label}</span>
      </div>
    </Card>
  );
}
