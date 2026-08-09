/**
 * The "show me your thinking" step (Req 8.1). After celebrating, ThinkMate
 * invites the child to explain how they figured it out. This is framed as
 * sharing their thinking with a friend — never as a test or a grade.
 *
 * One primary action per screen (design UX principle): a single multi-line
 * text area plus a friendly submit button. Input and button are disabled while
 * the explanation is being evaluated so a child can't double-submit.
 */

import { useState } from "react";
import type { FormEvent } from "react";

import { Button, Card, ChatBubble } from "@/components";

export interface ExplainPromptProps {
  /** Called with the trimmed explanation when the child submits. */
  onSubmit: (explanation: string) => void;
  /** True while the backend is evaluating the explanation. */
  submitting: boolean;
}

export function ExplainPrompt({ onSubmit, submitting }: ExplainPromptProps) {
  const [value, setValue] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || submitting) {
      return;
    }
    onSubmit(trimmed);
  };

  return (
    <Card animated className="space-y-4">
      <div className="flex justify-start">
        <ChatBubble from="mate">
          Can you explain how you figured it out? I'd love to hear your
          thinking!
        </ChatBubble>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <label className="block" htmlFor="child_explanation">
          <span className="mb-1 block font-semibold text-slate-700">
            Show me your thinking
          </span>
          <textarea
            id="child_explanation"
            name="child_explanation"
            rows={4}
            placeholder="I figured it out by…"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            disabled={submitting}
            className="w-full resize-none rounded-2xl border-2 border-brand-100 bg-white px-4 py-3 text-lg placeholder:text-slate-400 focus:border-brand-400 focus:outline-none focus-visible:ring-4 focus-visible:ring-brand-100"
          />
        </label>
        <Button
          type="submit"
          fullWidth
          loading={submitting}
          disabled={value.trim().length === 0}
        >
          Share my thinking
        </Button>
      </form>
    </Card>
  );
}
