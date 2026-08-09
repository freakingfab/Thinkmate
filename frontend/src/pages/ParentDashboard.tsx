/**
 * Parent dashboard (Req 12).
 *
 * Gated behind parent auth (redirects to login when signed out). On mount it
 * loads the dashboard for the authenticated parent (id taken from the auth
 * token) and composes the modular feature components:
 *   - OverviewCards       — counts + independent-solve-rate gauge (Req 12.1)
 *   - SubjectProgressList — per-subject strength + progress bars (Req 12.2)
 *   - RecentActivityList  — recent learning sessions (Req 12.2)
 *
 * Everything is framed as supportive learning-behaviour indicators, never an
 * intelligence score or ranking (Req 12.3).
 */

import { Link, Navigate } from "react-router-dom";

import { ApiError } from "@/api/client";
import { Button, Callout, Card, PageShell, Spinner } from "@/components";
import { useAuth } from "@/auth";
import {
  OverviewCards,
  RecentActivityList,
  SubjectProgressList,
} from "@/features/dashboard";
import { useDashboard } from "@/hooks/useDashboard";
import { routes } from "@/routes";

export function ParentDashboard() {
  const { parentToken, isParentAuthenticated, signOut } = useAuth();
  const parentId = parentToken?.parent_id;
  const dashboard = useDashboard(parentId);

  // Gate the dashboard behind parent auth.
  if (!isParentAuthenticated) {
    return <Navigate to={routes.login} replace />;
  }

  return (
    <PageShell
      wide
      title="Learning at a glance"
      subtitle="A supportive view of how things are going — not a score."
    >
      <div className="mb-4 flex justify-between gap-3">
        <Link to={routes.children}>
          <Button variant="secondary" size="md">
            Manage profiles
          </Button>
        </Link>
        <Button variant="ghost" size="md" onClick={signOut}>
          Sign out
        </Button>
      </div>

      {dashboard.isLoading && (
        <Card className="flex items-center justify-center gap-3 py-10">
          <Spinner />
          <span className="text-slate-500">Loading your dashboard…</span>
        </Card>
      )}

      {dashboard.isError && (
        <Card animated className="space-y-4">
          <div role="alert">
            <Callout tone="warning">
              {dashboard.error instanceof ApiError && dashboard.error.message
                ? dashboard.error.message
                : "We couldn't load the dashboard just now."}
            </Callout>
          </div>
          <Button variant="secondary" onClick={() => dashboard.refetch()}>
            Try again
          </Button>
        </Card>
      )}

      {dashboard.isSuccess && (
        <div className="space-y-5">
          <OverviewCards overview={dashboard.data.overview} />
          <SubjectProgressList subjects={dashboard.data.subjects} />
          <RecentActivityList items={dashboard.data.recent_activity} />
        </div>
      )}
    </PageShell>
  );
}
