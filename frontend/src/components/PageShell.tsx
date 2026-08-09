/**
 * Screen layout wrapper. Centres content in a comfortable column on a warm
 * gradient backdrop, keeping each screen focused on one primary action (design
 * UX principle). Optional title/subtitle render a friendly header.
 */

import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export interface PageShellProps {
  title?: string;
  subtitle?: string;
  children: ReactNode;
  /** Widen the content column (e.g. for the parent dashboard). */
  wide?: boolean;
  className?: string;
}

export function PageShell({
  title,
  subtitle,
  children,
  wide = false,
  className,
}: PageShellProps) {
  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-50 via-cream to-cream px-4 py-8">
      <div
        className={cn(
          "mx-auto w-full",
          wide ? "max-w-4xl" : "max-w-xl",
          className,
        )}
      >
        {(title || subtitle) && (
          <header className="mb-6 text-center">
            {title && (
              <h1 className="text-3xl font-extrabold text-brand-700">{title}</h1>
            )}
            {subtitle && (
              <p className="mt-2 text-lg text-slate-600">{subtitle}</p>
            )}
          </header>
        )}
        {children}
      </div>
    </div>
  );
}
