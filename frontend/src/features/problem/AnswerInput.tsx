/**
 * The child's answer box + submit button. One primary action per screen
 * (Req 15): a single large "Check my answer" tap target. The input and button
 * are disabled while an attempt is in flight so a child can't double-submit,
 * and the field clears after each successful submission so the next attempt
 * starts fresh.
 */

import { useState } from "react";
import type { FormEvent } from "react";

import { Button, TextInput } from "@/components";

export interface AnswerInputProps {
  /** Called with the trimmed child response when they submit an attempt. */
  onSubmit: (childResponse: string) => void;
  /** True while an attempt is being evaluated by the backend. */
  submitting: boolean;
  /** Disable input entirely (e.g. session no longer in progress). */
  disabled?: boolean;
}

export function AnswerInput({
  onSubmit,
  submitting,
  disabled = false,
}: AnswerInputProps) {
  const [value, setValue] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || submitting || disabled) {
      return;
    }
    onSubmit(trimmed);
    setValue("");
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <TextInput
        name="child_response"
        label="Your answer"
        placeholder="Type what you think…"
        value={value}
        onChange={(event) => setValue(event.target.value)}
        disabled={submitting || disabled}
        autoComplete="off"
      />
      <Button
        type="submit"
        fullWidth
        loading={submitting}
        disabled={disabled || value.trim().length === 0}
      >
        Check my answer
      </Button>
    </form>
  );
}
