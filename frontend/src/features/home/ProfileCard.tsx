/**
 * A single child profile as a big, tappable card. No password — one tap selects
 * the profile and starts a child session (Req 2.6). Large tap target, friendly
 * avatar derived from the nickname's first letter.
 */

import { Card } from "@/components";
import type { ChildProfile } from "@/api/types";
import { cn } from "@/lib/cn";

/** Rotating accent palette so profiles look distinct and playful. */
const ACCENTS = [
  "bg-brand-100 text-brand-700",
  "bg-grass-100 text-grass-600",
  "bg-sun-100 text-amber-700",
  "bg-berry-100 text-berry-500",
] as const;

export interface ProfileCardProps {
  profile: ChildProfile;
  /** Index used to pick an accent colour. */
  index?: number;
  onSelect: (profile: ChildProfile) => void;
  disabled?: boolean;
  /** Highlights this card while its selection is in flight. */
  loading?: boolean;
}

export function ProfileCard({
  profile,
  index = 0,
  onSelect,
  disabled,
  loading,
}: ProfileCardProps) {
  const accent = ACCENTS[index % ACCENTS.length];
  const initial = profile.nickname.trim().charAt(0).toUpperCase() || "?";

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={() => onSelect(profile)}
      aria-label={`Choose ${profile.nickname}`}
      className={cn(
        "w-full rounded-3xl text-left transition-transform focus:outline-none",
        "focus-visible:ring-4 focus-visible:ring-brand-200",
        "active:translate-y-0.5 disabled:opacity-60 disabled:cursor-not-allowed",
        !disabled && "hover:-translate-y-0.5",
      )}
    >
      <Card
        animated
        className={cn(
          "flex items-center gap-4",
          loading && "ring-2 ring-brand-300",
        )}
      >
        <div
          className={cn(
            "flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-3xl font-extrabold",
            accent,
          )}
          aria-hidden
        >
          {initial}
        </div>
        <div className="min-w-0">
          <p className="truncate text-2xl font-extrabold text-brand-700">
            {profile.nickname}
          </p>
          <p className="text-base text-slate-500">Age {profile.age}</p>
        </div>
      </Card>
    </button>
  );
}
