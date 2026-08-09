/**
 * Warm, personal greeting for the child home screen, e.g.
 * "Good afternoon, Sam! 👋". Age-appropriate and encouraging (Req 15.3).
 */

import { getGreeting } from "@/features/home/timeOfDay";

export interface GreetingProps {
  nickname: string;
  /** Optional injected date, mainly for tests. */
  now?: Date;
}

export function Greeting({ nickname, now }: GreetingProps) {
  return (
    <h1 className="text-3xl font-extrabold text-brand-700">
      {getGreeting(now)}, {nickname}! <span aria-hidden>👋</span>
    </h1>
  );
}
