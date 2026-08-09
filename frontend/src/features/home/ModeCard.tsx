/**
 * A single big, tappable learning-mode card (Solve / Explore / Challenge).
 * Large tap target with one primary action, warm and inviting (Req 15).
 */

import { Button, Card } from "@/components";
import type { ModeInfo } from "@/features/home/modes";
import { cn } from "@/lib/cn";

export interface ModeCardProps {
  info: ModeInfo;
  onSelect: (info: ModeInfo) => void;
  /** Disables the action while a session is being started. */
  disabled?: boolean;
  /** Shows a spinner on this card's button while its mode is starting. */
  loading?: boolean;
}

export function ModeCard({ info, onSelect, disabled, loading }: ModeCardProps) {
  return (
    <Card animated className="flex flex-col gap-4 text-center">
      <div
        className={cn(
          "mx-auto flex h-16 w-16 items-center justify-center rounded-2xl text-4xl",
          info.accentClassName,
        )}
        aria-hidden
      >
        {info.emoji}
      </div>
      <div className="space-y-1">
        <h2 className="text-2xl font-extrabold text-brand-700">{info.title}</h2>
        <p className="text-base text-slate-600">{info.description}</p>
      </div>
      <Button
        fullWidth
        loading={loading}
        disabled={disabled}
        onClick={() => onSelect(info)}
      >
        {info.cta}
      </Button>
    </Card>
  );
}
