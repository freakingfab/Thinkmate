/**
 * Parent page for managing child profiles: see existing profiles and add a new
 * one. Gated behind parent auth (redirects to login when signed out). This is
 * the missing piece that lets a parent set up a profile so a child can then
 * pick it on the home screen and start the learning loop.
 */

import { Link, Navigate } from "react-router-dom";

import { Button, PageShell } from "@/components";
import { useAuth } from "@/auth";
import { ChildList, CreateChildForm } from "@/features/children";
import { routes } from "@/routes";

export function ManageChildren() {
  const { isParentAuthenticated } = useAuth();

  if (!isParentAuthenticated) {
    return <Navigate to={routes.login} replace />;
  }

  return (
    <PageShell
      title="Manage profiles"
      subtitle="Set up who's learning, then let them pick their profile."
    >
      <div className="space-y-5">
        <ChildList />
        <CreateChildForm />

        <div className="flex flex-wrap justify-between gap-3 pt-2">
          <Link to={routes.dashboard}>
            <Button variant="secondary">View dashboard</Button>
          </Link>
          <Link to={routes.home}>
            <Button variant="ghost">Go to child home →</Button>
          </Link>
        </div>
      </div>
    </PageShell>
  );
}
