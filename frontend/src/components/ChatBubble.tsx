/**
 * Speech bubble for the conversational learning loop. ThinkMate's messages
 * (hints, questions, celebrations) come from the "mate" side; the child's
 * answers appear on the "child" side. Warm and rounded, like a chat with a
 * friendly helper rather than a form.
 */

import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export interface ChatBubbleProps {
  from?: "mate" | "child";
  children: ReactNode;
  className?: string;
}

export function ChatBubble({ from = "mate", children, className }: ChatBubbleProps) {
  const isMate = from === "mate";
  return (
    <div className={cn("flex", isMate ? "justify-start" : "justify-end")}>
      <div
        className={cn(
          "max-w-[85%] rounded-3xl px-5 py-3 text-lg leading-relaxed shadow-sm",
          isMate
            ? "rounded-tl-md bg-brand-50 text-slate-800"
            : "rounded-tr-md bg-brand-500 text-white",
          className,
        )}
      >
        {isMate && (
          <span className="mr-2" aria-hidden>
            🦉
          </span>
        )}
        {children}
      </div>
    </div>
  );
}

/**
 * A soft attention callout (tips, gentle notices). Not an error box — even
 * "info" and "warning" tones stay friendly and non-alarming.
 */
export interface CalloutProps {
  tone?: "info" | "success" | "warning";
  children: ReactNode;
  className?: string;
}

const toneStyles: Record<NonNullable<CalloutProps["tone"]>, string> = {
  info: "bg-brand-50 text-brand-800",
  success: "bg-grass-100 text-grass-600",
  warning: "bg-sun-100 text-amber-700",
};

export function Callout({ tone = "info", children, className }: CalloutProps) {
  return (
    <div
      className={cn(
        "rounded-2xl px-4 py-3 text-base font-medium",
        toneStyles[tone],
        className,
      )}
    >
      {children}
    </div>
  );
}
