/**
 * Next-step actions after the explain step (Req 8.4). Offers the child a
 * "try another problem" path and a gentle way back home.
 *
 * "Try a similar one" requests the next, slightly-harder problem via
 * `useNextProblem` and navigates to the new session's problem screen. The
 * primary action is the try-again button (one dominant action per screen); the
 * "back home" option is a quiet secondary.
 *
 * `canTryAnother` reflects the backend's `ExplanationResult.can_try_another`
 * flag — when the backend says the child shouldn't continue right now, we hide
 * the try-again path and only offer the calm way home.
 */

import { useNavigate } from "react-router-dom";

import { Button, Callout } from "@/components";
import { useNextProblem } from "@/hooks/useSessions";
import { problemPath, routes } from "@/routes";

export interface NextActionsProps {
  /** The just-completed session id, used to request the next problem. */
  sessionId: string;
  /** Whether the backend cleared the child to try another problem. */
  canTryAnother: boolean;
}

export function NextActions({ sessionId, canTryAnother }: NextActionsProps) {
  const navigate = useNavigate();
  const nextProblem = useNextProblem();

  const handleTryAnother = () => {
    nextProblem.mutate(sessionId, {
      onSuccess: (session) => {
        navigate(problemPath(session.id));
      },
    });
  };

  return (
    <div className="space-y-3">
      {canTryAnother && (
        <Button
          fullWidth
          onClick={handleTryAnother}
          loading={nextProblem.isPending}
        >
          Try a similar one ✨
        </Button>
      )}

      <Button
        variant="secondary"
        fullWidth
        onClick={() => navigate(routes.home)}
        disabled={nextProblem.isPending}
      >
        Back home
      </Button>

      {nextProblem.isError && (
        <Callout tone="warning">
          Hmm, I couldn't grab the next one. Let's try that again.
        </Callout>
      )}
    </div>
  );
}
