/**
 * Friendly, non-scary labels for the progressive hint ladder (H0..H4).
 *
 * The backend serialises `HintLevel` as an integer 0..4. To a child we never
 * show "level 3" or "you failed 3 times" — we show "Hint 1", "Hint 2", … and,
 * at the guided-solution level, a warm "Let's solve it together" (Req 15.1,
 * 15.3). Kept as a tiny pure module so the tone is consistent and testable.
 */

import { HintLevel } from "@/api/types";

/** A short, kid-friendly title for a hint at the given level. */
export function hintLabel(level: HintLevel): string {
  if (level >= HintLevel.H4GuidedSolution) {
    return "Let's solve it together";
  }
  // H0..H3 -> "Hint 1".."Hint 4" (1-based so it never reads as "hint zero").
  return `Hint ${level + 1}`;
}

/** The emoji that fronts a hint bubble; a hug for the guided-solution step. */
export function hintEmoji(level: HintLevel): string {
  return level >= HintLevel.H4GuidedSolution ? "🤝" : "💡";
}

/** True when we've reached the gentle, solve-it-together guided step. */
export function isGuidedSolution(level: HintLevel): boolean {
  return level >= HintLevel.H4GuidedSolution;
}
