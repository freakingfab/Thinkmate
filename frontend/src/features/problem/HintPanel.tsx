/**
 * Shows the current hint and offers "another hint?" (Req 3.4, 6.1).
 *
 * The backend owns hint-level selection: each new attempt may return a
 * higher-level hint per the progressive logic. So "I need another hint" simply
 * re-submits the child's most recent answer, prompting the Learning Engine to
 * escalate to the next level. The panel shows the level in a friendly,
 * non-scary way ("Hint 1", "Let's solve it together") via `hintLabel`, and a
 * gentle "how much we're helping" indicator so escalation never feels like
 * failure.
 */

import { Button, Card, ChatBubble, HintProgress } from "@/components";
import type { HintPayload } from "@/api/types";
import {
  hintEmoji,
  hintLabel,
  isGuidedSolution,
} from "@/features/problem/hintLabels";

export interface HintPanelProps {
  hint: HintPayload;
  /**
   * Ask for another (usually stronger) hint. Omitted/disabled once we've
   * reached the guided-solution step, where there's nothing further to escalate
   * to. Re-runs the attempt so the backend can escalate the level.
   */
  onAnotherHint?: () => void;
  /** True while the follow-up hint request is in flight. */
  requesting?: boolean;
}

export function HintPanel({ hint, onAnotherHint, requesting }: HintPanelProps) {
  const guided = isGuidedSolution(hint.level);

  return (
    <Card className="space-y-4 bg-sun-100/60">
      <div className="flex items-center gap-2 font-display font-bold text-amber-700">
        <span aria-hidden>{hintEmoji(hint.level)}</span>
        <span>{hintLabel(hint.level)}</span>
      </div>

      <ChatBubble from="mate">{hint.text}</ChatBubble>

      <HintProgress level={hint.level} />

      {!guided && onAnotherHint && (
        <Button
          variant="secondary"
          fullWidth
          onClick={onAnotherHint}
          loading={requesting}
        >
          I need another hint →
        </Button>
      )}
    </Card>
  );
}
