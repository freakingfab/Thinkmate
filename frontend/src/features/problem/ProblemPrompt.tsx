/**
 * Renders the problem the child is working on, framed warmly as a "challenge"
 * rather than a test (Req 3.1, 15.3). Shows the subject/topic as a gentle tag,
 * the problem text in a friendly ThinkMate bubble, and — for multiple-choice
 * problems — the answer choices so the child knows what to pick.
 */

import { Card, ChatBubble } from "@/components";
import { ProblemKind } from "@/api/types";
import type { Problem } from "@/api/types";

export interface ProblemPromptProps {
  problem: Problem;
}

export function ProblemPrompt({ problem }: ProblemPromptProps) {
  const isMultipleChoice =
    problem.kind === ProblemKind.MultipleChoice &&
    problem.choices &&
    problem.choices.length > 0;

  return (
    <Card animated className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <span className="rounded-full bg-brand-50 px-3 py-1 text-sm font-semibold text-brand-700">
          🧩 Challenge
        </span>
        <span className="text-sm text-slate-500">
          {problem.subject} · {problem.topic}
        </span>
      </div>

      <ChatBubble from="mate">{problem.text}</ChatBubble>

      {isMultipleChoice && (
        <ul className="space-y-2">
          {problem.choices?.map((choice, index) => (
            <li
              key={choice}
              className="flex items-center gap-3 rounded-2xl bg-cream px-4 py-2 text-lg text-slate-700"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-100 font-bold text-brand-700">
                {String.fromCharCode(65 + index)}
              </span>
              <span>{choice}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
