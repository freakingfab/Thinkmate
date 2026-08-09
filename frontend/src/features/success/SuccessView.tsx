/**
 * Composes the celebrate -> explain -> feedback -> try-again flow (task 17.3).
 *
 * Flow (Req 8.1, 8.4, 15.2):
 *  1. Celebration — "You got it!" with the child's answer.
 *  2. ExplainPrompt — invite the child to share how they figured it out,
 *     submitting to the explanation endpoint via `useSubmitExplanation`.
 *  3. ExplanationFeedback — encouraging feedback (never framed as a grade).
 *  4. NextActions — "Try a similar one" (useNextProblem) + "Back home".
 *
 * The explain prompt and the feedback are shown together once an explanation
 * has been evaluated, so the child sees their thinking acknowledged before
 * choosing what to do next. One primary action is emphasised at each stage.
 */

import { Callout, PageShell } from "@/components";
import type { ExplanationResult, LearningSession } from "@/api/types";
import { useSubmitExplanation } from "@/hooks/useSessions";
import { Celebration } from "@/features/success/Celebration";
import { ExplainPrompt } from "@/features/success/ExplainPrompt";
import { ExplanationFeedback } from "@/features/success/ExplanationFeedback";
import { NextActions } from "@/features/success/NextActions";

export interface SuccessViewProps {
  session: LearningSession;
}

export function SuccessView({ session }: SuccessViewProps) {
  const submitExplanation = useSubmitExplanation(session.id);
  const result: ExplanationResult | undefined = submitExplanation.data;

  const answer = session.expected_answer || session.problem.canonical_answer;

  const handleExplain = (explanation: string) => {
    submitExplanation.mutate({ child_explanation: explanation });
  };

  return (
    <PageShell title="You did it! 🎉">
      <div className="space-y-5">
        <Celebration
          answer={answer}
          subject={session.subject}
          topic={session.topic}
        />

        {result ? (
          <>
            <ExplanationFeedback result={result} />
            <NextActions
              sessionId={session.id}
              canTryAnother={result.can_try_another}
            />
          </>
        ) : (
          <ExplainPrompt
            onSubmit={handleExplain}
            submitting={submitExplanation.isPending}
          />
        )}

        {submitExplanation.isError && (
          <Callout tone="warning">
            Oops, that didn't send. Let's try sharing your thinking again.
          </Callout>
        )}
      </div>
    </PageShell>
  );
}
