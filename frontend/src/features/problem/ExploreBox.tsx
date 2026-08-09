/**
 * Minimal Explore-mode surface (Req 4.2). The child asks a free-form question
 * and ThinkMate replies with a guiding question, a factual answer with context,
 * or a safe redirect — the AI Module decides which; the UI just renders the
 * returned text warmly. This keeps Explore mode from breaking navigation while
 * the primary focus stays on the Solve/Challenge problem+hint loop.
 */

import { useState } from "react";
import type { FormEvent } from "react";

import { Button, Callout, Card, ChatBubble, TextInput } from "@/components";
import { ExploreKind } from "@/api/types";
import type { ExploreChildContext, ExploreResponse } from "@/api/types";
import { useExplore } from "@/hooks/useExplore";

export interface ExploreBoxProps {
  /** Optional context (age/grade/subject/topic) to tailor the response. */
  childContext?: ExploreChildContext;
}

export function ExploreBox({ childContext }: ExploreBoxProps) {
  const explore = useExplore();
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<ExploreResponse | null>(null);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || explore.isPending) {
      return;
    }
    explore.mutate(
      { question: trimmed, child_context: childContext ?? null },
      { onSuccess: (response) => setAnswer(response) },
    );
  };

  return (
    <Card animated className="space-y-4">
      <div className="flex items-center gap-2 font-display font-bold text-brand-700">
        <span aria-hidden>🔭</span>
        <span>Ask me anything!</span>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <TextInput
          name="explore_question"
          label="What are you curious about?"
          placeholder="e.g. Why is the sky blue?"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          disabled={explore.isPending}
          autoComplete="off"
        />
        <Button
          type="submit"
          fullWidth
          loading={explore.isPending}
          disabled={question.trim().length === 0}
        >
          Ask ThinkMate
        </Button>
      </form>

      {answer && (
        <ChatBubble from="mate">
          {answer.kind === ExploreKind.SafeEscalation ? "💛 " : ""}
          {answer.text}
        </ChatBubble>
      )}

      {explore.isError && (
        <Callout tone="warning">
          Hmm, I couldn't think of an answer just yet. Let's try asking again.
        </Callout>
      )}
    </Card>
  );
}
