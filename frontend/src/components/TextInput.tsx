/**
 * Large, friendly text input with an optional label and gentle validation note.
 * Big tap/typing target with rounded corners to match the playful theme.
 */

import { forwardRef } from "react";
import type { InputHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export interface TextInputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  /** Gentle helper or validation note shown under the field. */
  note?: string;
}

export const TextInput = forwardRef<HTMLInputElement, TextInputProps>(
  function TextInput({ label, note, className, id, ...rest }, ref) {
    const inputId = id ?? rest.name;
    return (
      <label className="block" htmlFor={inputId}>
        {label && (
          <span className="mb-1 block font-semibold text-slate-700">
            {label}
          </span>
        )}
        <input
          ref={ref}
          id={inputId}
          className={cn(
            "w-full rounded-2xl border-2 border-brand-100 bg-white px-4 py-3 text-lg",
            "placeholder:text-slate-400 focus:border-brand-400 focus:outline-none",
            "focus-visible:ring-4 focus-visible:ring-brand-100",
            className,
          )}
          {...rest}
        />
        {note && <span className="mt-1 block text-sm text-slate-500">{note}</span>}
      </label>
    );
  },
);
