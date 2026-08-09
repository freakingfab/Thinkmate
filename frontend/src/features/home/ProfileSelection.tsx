/**
 * Profile selection screen (Req 2.6). Lists the parent's child profiles and
 * lets a child pick one with a single tap — no child password. Selecting a
 * profile starts a Child_Session (stored in auth context) which then reveals
 * the child home.
 *
 * This is the "who's learning today?" surface: one clear action (choose a
 * profile), warm and welcoming.
 */

import { Link } from "react-router-dom";

import { Callout, PageShell, Spinner } from "@/components";
import type { ChildProfile } from "@/api/types";
import { useChildren, useSelectChild } from "@/hooks";
import { ProfileCard } from "@/features/home/ProfileCard";
import { routes } from "@/routes";

export function ProfileSelection() {
  const { data: profiles, isLoading, isError } = useChildren();
  const selectChild = useSelectChild();

  const handleSelect = (profile: ChildProfile) => {
    // One tap starts a child session; the selecting card shows a spinner.
    selectChild.mutate(profile.id);
  };

  return (
    <PageShell
      title="Who's learning today?"
      subtitle="Tap your name to start."
    >
      <div className="space-y-4">
        {isLoading && (
          <div className="flex justify-center py-8">
            <Spinner />
          </div>
        )}

        {isError && (
          <Callout tone="warning">
            We couldn't load profiles right now. Please try again in a moment.
          </Callout>
        )}

        {!isLoading && !isError && (profiles?.length ?? 0) === 0 && (
          <Callout tone="info">
            No profiles yet! A grown-up can add one to get started.
          </Callout>
        )}

        {profiles?.map((profile, index) => (
          <ProfileCard
            key={profile.id}
            profile={profile}
            index={index}
            onSelect={handleSelect}
            disabled={selectChild.isPending}
            loading={
              selectChild.isPending && selectChild.variables === profile.id
            }
          />
        ))}

        {selectChild.isError && (
          <Callout tone="warning">
            Something went wrong starting your session. Let's try that again.
          </Callout>
        )}

        <div className="pt-2 text-center">
          <Link
            to={routes.login}
            className="text-sm font-semibold text-brand-600 hover:underline"
          >
            I'm a grown-up →
          </Link>
        </div>
      </div>
    </PageShell>
  );
}
