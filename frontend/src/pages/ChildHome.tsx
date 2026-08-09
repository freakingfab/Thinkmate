/**
 * Child home screen (task 17.1). Composes the two child-facing entry surfaces:
 *
 *  - No active child session  -> ProfileSelection ("who's learning today?")
 *  - Active child session      -> ModeSelection (greeting + Solve/Explore/Challenge)
 *
 * The gate keeps a single route (`/`) responsible for both states, using the
 * auth context's `hasChildSession` flag. Profile selection needs a signed-in
 * parent to list profiles; when no parent is signed in the child is nudged to
 * fetch a grown-up (handled inside ProfileSelection's empty/needs-auth states).
 */

import { ModeSelection, ProfileSelection } from "@/features/home";
import { useAuth } from "@/auth";

export function ChildHome() {
  const { hasChildSession, childSession } = useAuth();

  if (hasChildSession && childSession) {
    return <ModeSelection childSession={childSession} />;
  }

  return <ProfileSelection />;
}
