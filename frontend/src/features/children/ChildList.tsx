/**
 * Read-only list of the parent's existing child profiles, shown alongside the
 * create form so a parent can see who's already set up.
 */

import { Callout, Card, Spinner } from "@/components";
import { useChildren } from "@/hooks/useChildren";

export function ChildList() {
  const { data: profiles, isLoading, isError } = useChildren();

  return (
    <Card animated className="space-y-3">
      <h2 className="font-display text-xl font-bold text-slate-800">
        Your children
      </h2>

      {isLoading && (
        <div className="flex justify-center py-4">
          <Spinner />
        </div>
      )}

      {isError && (
        <Callout tone="warning">
          We couldn't load profiles right now. Please try again in a moment.
        </Callout>
      )}

      {!isLoading && !isError && (profiles?.length ?? 0) === 0 && (
        <p className="rounded-2xl bg-brand-50 px-4 py-6 text-center text-slate-500">
          No profiles yet. Add one below to get started.
        </p>
      )}

      {profiles && profiles.length > 0 && (
        <ul className="space-y-2">
          {profiles.map((profile) => (
            <li
              key={profile.id}
              className="flex items-center gap-3 rounded-2xl bg-white/70 px-4 py-3 ring-1 ring-brand-50"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-100 text-lg font-extrabold text-brand-700">
                {profile.nickname.trim().charAt(0).toUpperCase() || "?"}
              </span>
              <div className="min-w-0">
                <p className="truncate font-semibold text-slate-700">
                  {profile.nickname}
                </p>
                <p className="text-sm text-slate-400">
                  Age {profile.age} ·{" "}
                  {profile.preferred_subjects.join(", ") || "No subjects yet"}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
