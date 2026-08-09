/**
 * Create-a-child-profile form (parent side).
 *
 * Collects only the minimal, non-PII fields ThinkMate stores for a child
 * (nickname, age 8-12, grade, preferred subjects) — matching the backend's
 * data-minimization rules. On success the parent's child list refreshes so the
 * new profile is immediately selectable on the child home.
 */

import { useState } from "react";
import type { FormEvent } from "react";

import { ApiError } from "@/api/client";
import { Button, Callout, Card, TextInput } from "@/components";
import { ALLOWED_SUBJECTS } from "@/api/types";
import type { Subject } from "@/api/types";
import { useCreateChild } from "@/hooks/useChildren";
import { cn } from "@/lib/cn";

export function CreateChildForm() {
  const createChild = useCreateChild();

  const [nickname, setNickname] = useState("");
  const [age, setAge] = useState("10");
  const [grade, setGrade] = useState("5");
  const [subjects, setSubjects] = useState<Subject[]>(["Mathematics"]);
  const [error, setError] = useState<string | null>(null);
  const [justAdded, setJustAdded] = useState<string | null>(null);

  const toggleSubject = (subject: Subject) => {
    setSubjects((current) =>
      current.includes(subject)
        ? current.filter((s) => s !== subject)
        : [...current, subject],
    );
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setJustAdded(null);

    const ageNum = Number(age);
    const gradeNum = Number(grade);

    if (!nickname.trim()) {
      setError("Please enter a nickname.");
      return;
    }
    if (!Number.isInteger(ageNum) || ageNum < 8 || ageNum > 12) {
      setError("Age must be between 8 and 12.");
      return;
    }
    if (!Number.isInteger(gradeNum) || gradeNum < 0) {
      setError("Please enter a valid grade.");
      return;
    }

    createChild.mutate(
      {
        nickname: nickname.trim(),
        age: ageNum,
        grade: gradeNum,
        preferred_subjects: subjects,
      },
      {
        onSuccess: (profile) => {
          setJustAdded(profile.nickname);
          setNickname("");
          setAge("10");
          setGrade("5");
          setSubjects(["Mathematics"]);
        },
        onError: (err) => {
          setError(
            err instanceof ApiError && err.message
              ? err.message
              : "We couldn't add that profile. Please try again.",
          );
        },
      },
    );
  };

  return (
    <Card animated className="space-y-4">
      <div>
        <h2 className="font-display text-xl font-bold text-slate-800">
          Add a child profile
        </h2>
        <p className="text-sm text-slate-500">
          We only store a nickname, age, grade, and favourite subjects.
        </p>
      </div>

      <form className="space-y-4" onSubmit={handleSubmit} noValidate>
        <TextInput
          label="Nickname"
          name="nickname"
          placeholder="e.g. Alex"
          value={nickname}
          onChange={(e) => setNickname(e.target.value)}
          required
        />

        <div className="grid grid-cols-2 gap-3">
          <TextInput
            label="Age"
            name="age"
            type="number"
            min={8}
            max={12}
            value={age}
            onChange={(e) => setAge(e.target.value)}
            note="8–12"
          />
          <TextInput
            label="Grade"
            name="grade"
            type="number"
            min={0}
            value={grade}
            onChange={(e) => setGrade(e.target.value)}
          />
        </div>

        <div>
          <span className="mb-2 block font-semibold text-slate-700">
            Favourite subjects
          </span>
          <div className="flex flex-wrap gap-2">
            {ALLOWED_SUBJECTS.map((subject) => {
              const active = subjects.includes(subject);
              return (
                <button
                  key={subject}
                  type="button"
                  onClick={() => toggleSubject(subject)}
                  aria-pressed={active}
                  className={cn(
                    "rounded-full px-4 py-2 text-sm font-semibold transition-colors",
                    active
                      ? "bg-brand-500 text-white"
                      : "bg-brand-50 text-brand-700 hover:bg-brand-100",
                  )}
                >
                  {subject}
                </button>
              );
            })}
          </div>
        </div>

        {error && (
          <div role="alert">
            <Callout tone="warning">{error}</Callout>
          </div>
        )}
        {justAdded && (
          <Callout tone="success">
            Added {justAdded}! They can now pick their profile on the home
            screen. 🎉
          </Callout>
        )}

        <Button type="submit" fullWidth loading={createChild.isPending}>
          Add profile
        </Button>
      </form>
    </Card>
  );
}
