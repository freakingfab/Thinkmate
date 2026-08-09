/**
 * Problem + progressive hint screen (task 17.2).
 *
 * Reads the session id from the route, loads the session via `useSession`, then
 * composes the modular problem feature:
 *  - Solve/Challenge sessions -> the attempt-and-hint loop (SolveView), which
 *    submits attempts, shows non-shaming feedback + progressive hints, and
 *    navigates to the success route on a correct answer (Req 3.2, 3.4, 5.2,
 *    6.1, 15.1).
 *  - Explore sessions -> a minimal "ask me anything" box (ExploreBox), so
 *    Explore mode has a working surface without breaking navigation (Req 4.2).
 *
 * All learning strategy (evaluation, hint-level selection) lives in the backend;
 * this screen only orchestrates the UI and the React Query mutations.
 */

import { useParams } from "react-router-dom";

import { Callout, PageShell, Spinner } from "@/components";
import { LearningMode } from "@/api/types";
import { useSession } from "@/hooks/useSessions";
import { ExploreBox, SolveView } from "@/features/problem";

export function ProblemPage() {
  const { sessionId } = useParams();
  const { data: session, isLoading, isError } = useSession(sessionId);

  if (isLoading) {
    return (
      <PageShell title="Getting your challenge ready…">
        <div className="flex justify-center py-12">
          <Spinner />
        </div>
      </PageShell>
    );
  }

  if (isError || !session) {
    return (
      <PageShell title="Hmm, something's missing">
        <Callout tone="warning">
          We couldn't find that session. Let's head back and pick again.
        </Callout>
      </PageShell>
    );
  }

  if (session.mode === LearningMode.Explore) {
    return (
      <PageShell title="Let's explore together">
        <ExploreBox
          childContext={{
            subject: session.subject,
            topic: session.topic,
          }}
        />
      </PageShell>
    );
  }

  return <SolveView session={session} />;
}
