/**
 * The Solve/Challenge problem+hint loop (Req 3.2, 3.4, 5.2, 6.1, 15.1).
 *
 * Flow:
 *  - Show the problem (ProblemPrompt).
 *  - Child submits an answer (AnswerInput) -> useSubmitAttempt mutation.
 *  - On `solved` -> navigate to the success route (built in task 17.3).
 *  - Otherwise -> show non-shaming feedback (AttemptFeedback) and the returned
 *    hint (HintPanel), then let the child try again.
 *  - "I need another hint" re-submits the child's last answer so the backend
 *    can escalate to a higher hint level (the backend is the source of truth
 *    for evaluation + hint-level progression).
 *
 * The backend owns evaluation and hint selection; this view only tracks the
 * latest attempt outcome and the child's last answer (needed to request an
 * escalated hint).
 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { Callout, PageShell } from "@/components";
import type { AttemptResult, LearningSession } from "@/api/types";
import { SessionResult } from "@/api/types";
import { useSubmitAttempt } from "@/hooks/useSessions";
import { successPath } from "@/routes";
import { AnswerInput } from "@/features/problem/AnswerInput";
import { AttemptFeedback } from "@/features/problem/AttemptFeedback";
import { HintPanel } from "@/features/problem/HintPanel";
import { ProblemPrompt } from "@/features/problem/ProblemPrompt";

export interface SolveViewProps {
  session: LearningSession;
}

export function SolveView({ session }: SolveViewProps) {
  const navigate = useNavigate();
  const submitAttempt = useSubmitAttempt(session.id);

  // Latest attempt outcome from the backend (feedback + optional hint).
  const [result, setResult] = useState<AttemptResult | null>(null);
  // The child's most recent answer, replayed when they ask for another hint.
  const [lastAnswer, setLastAnswer] = useState<string>("");

  const alreadyComplete = session.final_result !== SessionResult.InProgress;

  const runAttempt = (childResponse: string) => {
    setLastAnswer(childResponse);
    submitAttempt.mutate(
      { child_response: childResponse },
      {
        onSuccess: (attemptResult) => {
          if (attemptResult.solved) {
            navigate(successPath(session.id));
            return;
          }
          setResult(attemptResult);
        },
      },
    );
  };

  // "Another hint?" replays the last answer so the backend escalates the level.
  const handleAnotherHint = () => {
    if (lastAnswer) {
      runAttempt(lastAnswer);
    }
  };

  return (
    <PageShell title="Let's think it through">
      <div className="space-y-5">
        <ProblemPrompt problem={session.problem} />

        {result && (
          <>
            <AttemptFeedback evaluation={result.evaluation} />
            {result.hint && (
              <HintPanel
                hint={result.hint}
                onAnotherHint={handleAnotherHint}
                requesting={submitAttempt.isPending}
              />
            )}
          </>
        )}

        {alreadyComplete ? (
          <Callout tone="success">
            You've already finished this one — nice work! 🎉
          </Callout>
        ) : (
          <AnswerInput
            onSubmit={runAttempt}
            submitting={submitAttempt.isPending}
          />
        )}

        {submitAttempt.isError && (
          <Callout tone="warning">
            Oops, that didn't go through. Let's try sending it again.
          </Callout>
        )}
      </div>
    </PageShell>
  );
}
