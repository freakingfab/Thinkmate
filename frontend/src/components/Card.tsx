/**
 * Soft, rounded content container — the basic building block for every screen.
 * Warm cream/white surface with a gentle shadow, never a boxy portal panel.
 */

import type { HTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** Adds a subtle pop-in entrance animation. */
  animated?: boolean;
}

export function Card({ animated = false, className, children, ...rest }: CardProps) {
  return (
    <div
      className={cn(
        "rounded-3xl bg-white/90 p-6 shadow-soft ring-1 ring-brand-50",
        animated && "animate-pop-in",
        className,
      )}
      {...rest}
    >
      {children}
    </div>
  );
}
