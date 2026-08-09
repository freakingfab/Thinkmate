/**
 * A friendly progress indicator. Used both as a generic value bar and, via
 * `HintProgress`, to show how far along the gentle→guided hint ladder a child
 * is — framed as "help level", never as a failure meter.
 */

import { cn } from "@/lib/cn";
import { HintLevel } from "@/api/types";

export interface ProgressBarProps {
  /** 0..1 fraction of completion. */
  value: number;
  className?: string;
  colorClassName?: string;
  label?: string;
}

export function ProgressBar({
  value,
  className,
  colorClassName = "bg-grass-500",
  label,
}: ProgressBarProps) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  return (
    <div className={cn("w-full", className)}>
      {label && (
        <div className="mb-1 text-sm font-semibold text-slate-600">{label}</div>
      )}
      <div className="h-4 w-full overflow-hidden rounded-full bg-brand-50">
        <div
          className={cn("h-full rounded-full transition-all", colorClassName)}
          style={{ width: `${pct}%` }}
          role="progressbar"
          aria-valuenow={Math.round(pct)}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>
    </div>
  );
}

/** Shows the current hint level as a gentle "how much help" indicator (H0..H4). */
export function HintProgress({ level }: { level: HintLevel }) {
  const fraction = level / HintLevel.H4GuidedSolution;
  return (
    <ProgressBar
      value={fraction}
      colorClassName="bg-sun-500"
      label="How much we're helping"
    />
  );
}
