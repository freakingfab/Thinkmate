/**
 * Primary tap target. Large, rounded, and friendly with a satisfying press.
 *
 * There should be *one* primary action per screen (design UX principle), so the
 * default `primary` variant is visually dominant; `secondary` and `ghost` are
 * for supporting actions. Sizes default to large for easy tapping by kids.
 */

import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

type Variant = "primary" | "secondary" | "ghost";
type Size = "md" | "lg";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  fullWidth?: boolean;
  loading?: boolean;
}

const base =
  "inline-flex items-center justify-center gap-2 font-display font-bold rounded-2xl " +
  "transition-transform active:translate-y-0.5 focus:outline-none focus-visible:ring-4 " +
  "focus-visible:ring-brand-200 disabled:opacity-60 disabled:cursor-not-allowed select-none";

const variants: Record<Variant, string> = {
  primary: "bg-brand-500 text-white shadow-soft hover:bg-brand-600",
  secondary: "bg-white text-brand-700 border-2 border-brand-200 hover:bg-brand-50",
  ghost: "bg-transparent text-brand-700 hover:bg-brand-50",
};

const sizes: Record<Size, string> = {
  md: "px-5 py-2.5 text-base min-h-[44px]",
  lg: "px-7 py-4 text-lg min-h-[56px]",
};

export function Button({
  variant = "primary",
  size = "lg",
  fullWidth = false,
  loading = false,
  className,
  children,
  disabled,
  ...rest
}: ButtonProps) {
  return (
    <button
      className={cn(
        base,
        variants[variant],
        sizes[size],
        fullWidth && "w-full",
        className,
      )}
      disabled={disabled || loading}
      {...rest}
    >
      {loading ? "…" : children}
    </button>
  );
}
