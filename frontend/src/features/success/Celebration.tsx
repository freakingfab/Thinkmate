/**
 * Warm, celebratory banner shown the moment a child solves a problem
 * (Req 15.2 — celebrate a correct answer). Deliberately joyful but calm:
 * a big "You got it!" with the answer the child arrived at, framed as a win
 * rather than a grade. No scores, no comparisons, no shaming language.
 */

import { Card, ChatBubble } from "@/components";

export interface CelebrationProps {
  /** The answer the child arrived at (shown back to them proudly). */
  answer: string;
  /** Optional subject/topic tag for a little context. */
  subject?: string;
  topic?: string;
}

export function Celebration({ answer, subject, topic }: CelebrationProps) {
  return (
    <Card animated className="space-y-4 text-center">
      <div className="text-6xl" aria-hidden>
        🎉
      </div>
      <h2 className="text-2xl font-extrabold text-brand-700">You got it!</h2>

      {(subject || topic) && (
        <p className="text-sm text-slate-500">
          {[subject, topic].filter(Boolean).join(" · ")}
        </p>
      )}

      <div className="flex justify-center">
        <ChatBubble from="mate">
          Your answer: <span className="font-bold">{answer}</span> — nice
          thinking! 🌟
        </ChatBubble>
      </div>
    </Card>
  );
}
