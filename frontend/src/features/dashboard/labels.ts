/**
 * Presentation helpers for the parent dashboard.
 *
 * The single, important rule that lives here (Req 12.3): every label is framed
 * as a supportive *learning behavior* indicator. Nothing here produces an
 * "intelligence score", grade, rank, or comparison of the child against others.
 * The words are warm and behaviour-focused ("Learning independently", "Growing
 * with support") rather than evaluative ("smart", "top", "score").
 */

import { SessionResult, StrengthLabel } from "@/api/types";
import type { LearningMode } from "@/api/types";

/** Tailwind colour classes for a strength label's progress bar + chip. */
export interface StrengthStyle {
  /** Encouraging, behaviour-focused caption (never a score/rank). */
  caption: string;
  /** Progress bar fill colour. */
  barClassName: string;
  /** Chip background + text colour. */
  chipClassName: string;
}

/**
 * Maps a backend StrengthLabel to warm, behaviour-focused presentation.
 * The captions intentionally describe *how learning is going*, not how "good"
 * or "smart" the child is.
 */
export function strengthStyle(strength: StrengthLabel): StrengthStyle {
  switch (strength) {
    case StrengthLabel.Strong:
      return {
        caption: "Learning independently",
        barClassName: "bg-grass-500",
        chipClassName: "bg-grass-100 text-grass-600",
      };
    case StrengthLabel.Improving:
      return {
        caption: "Growing steadily",
        barClassName: "bg-brand-400",
        chipClassName: "bg-brand-50 text-brand-800",
      };
    case StrengthLabel.NeedsPractice:
      return {
        caption: "Practising with support",
        barClassName: "bg-sun-500",
        chipClassName: "bg-sun-100 text-amber-700",
      };
    case StrengthLabel.JustStarting:
    default:
      return {
        caption: "Just getting started",
        barClassName: "bg-brand-200",
        chipClassName: "bg-brand-50 text-brand-700",
      };
  }
}

/** Warm, non-evaluative phrasing for how a session wrapped up (Req 12.2). */
export function sessionResultCopy(result: SessionResult): {
  label: string;
  emoji: string;
  className: string;
} {
  switch (result) {
    case SessionResult.SolvedIndependently:
      return {
        label: "Solved on their own",
        emoji: "🌟",
        className: "bg-grass-100 text-grass-600",
      };
    case SessionResult.SolvedWithHints:
      return {
        label: "Solved with a few hints",
        emoji: "🌱",
        className: "bg-brand-50 text-brand-800",
      };
    case SessionResult.NeededSolution:
      return {
        label: "Worked through it together",
        emoji: "🤝",
        className: "bg-sun-100 text-amber-700",
      };
    case SessionResult.InProgress:
      return {
        label: "In progress",
        emoji: "✏️",
        className: "bg-brand-50 text-brand-700",
      };
    case SessionResult.Abandoned:
    default:
      return {
        label: "Paused for now",
        emoji: "⏸️",
        className: "bg-slate-100 text-slate-600",
      };
  }
}

/** Friendly label for a learning mode. */
export function modeLabel(mode: LearningMode): string {
  switch (mode) {
    case "Solve":
      return "Solve";
    case "Explore":
      return "Explore";
    case "Challenge":
      return "Challenge";
    default:
      return mode;
  }
}

/** Formats a percentage from a 0..1 rate for display (e.g. 0.66 -> "66%"). */
export function formatRate(rate: number): string {
  const clamped = Math.max(0, Math.min(1, rate));
  return `${Math.round(clamped * 100)}%`;
}

/** Human-friendly relative-ish timestamp for the activity feed. */
export function formatActivityTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
