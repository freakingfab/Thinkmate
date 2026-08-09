/**
 * Celebration + explain-your-answer screen (task 17.3).
 *
 * Reads the session id from the route, loads the solved session via
 * `useSession`, then composes the modular success feature (SuccessView):
 * celebrate -> invite the child to explain their thinking -> show encouraging
 * feedback -> offer "try a similar one" / "back home" (Req 8.1, 8.4, 15.2).
 *
 * All strategy (explanation evaluation, next-problem difficulty) lives in the
 * backend; this screen only orchestrates the UI and the React Query mutations.
 */

import { useParams } from "react-router-dom";

import { Callout, PageShell, Spinner } from "@/components";
import { useSession } from "@/hooks/useSessions";
import { SuccessView } from "@/features/success";

export function SuccessPage() {
  const { sessionId } = useParams();
  const { data: session, isLoading, isError } = useSession(sessionId);

  if (isLoading) {
    return (
      <PageShell title="Celebrating your win…">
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

  return <SuccessView session={session} />;
}
