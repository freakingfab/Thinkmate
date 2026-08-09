/**
 * Static metadata for the three learning modes (Req 3.1, 4.1, 5.1). Kept as
 * data (not JSX) so it's easy to map over and test. Each mode card presents a
 * single primary action (design UX principle: one action per screen surface).
 */

import { LearningMode } from "@/api/types";

export interface ModeInfo {
  mode: LearningMode;
  emoji: string;
  title: string;
  /** Short, friendly, age-appropriate description for ages 8–12. */
  description: string;
  /** Call-to-action label on the card's primary button. */
  cta: string;
  /** Accent utility classes for the card's icon badge. */
  accentClassName: string;
}

export const MODES: readonly ModeInfo[] = [
  {
    mode: LearningMode.Solve,
    emoji: "🧩",
    title: "Solve",
    description: "Work through a problem step by step, with hints when you need them.",
    cta: "Let's solve",
    accentClassName: "bg-brand-100 text-brand-700",
  },
  {
    mode: LearningMode.Explore,
    emoji: "🔭",
    title: "Explore",
    description: "Ask your own questions and discover the answer by thinking it through.",
    cta: "Let's explore",
    accentClassName: "bg-grass-100 text-grass-600",
  },
  {
    mode: LearningMode.Challenge,
    emoji: "⚡️",
    title: "Challenge",
    description: "Take on a fresh problem and stretch what you can do.",
    cta: "Challenge me",
    accentClassName: "bg-sun-100 text-amber-700",
  },
] as const;
