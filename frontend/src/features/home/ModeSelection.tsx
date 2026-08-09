/**
 * Mode selection — the heart of the child home. Shows a personal greeting, a
 * gentle progress indicator, and three big mode cards (Solve / Explore /
 * Challenge). Picking a mode starts a session and moves the child into the
 * problem flow (Req 3.1, 4.1, 5.1).
 *
 * The Learning Engine owns problem selection; here we just start a session with
 * a sensible default subject/topic/skill and navigate to the problem route
 * (built out in task 17.2). One primary action per card (Req 15).
 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { Callout, PageShell, ProgressBar } from "@/components";
import { LearningMode } from "@/api/types";
import type { ChildSession, StartSessionRequest } from "@/api/types";
import { useStartSession } from "@/hooks";
import { Greeting } from "@/features/home/Greeting";
import { ModeCard } from "@/features/home/ModeCard";
import { MODES } from "@/features/home/modes";
import type { ModeInfo } from "@/features/home/modes";
import { problemPath } from "@/routes";

/**
 * Default problem coordinates used when starting a session from the home
 * screen. The Learning Engine picks the actual problem; richer subject/topic
 * pickers can come later. Kept here so the mapping is explicit and testable.
 */
const DEFAULT_START: Pick<StartSessionRequest, "subject" | "topic" | "skill"> = {
  subject: "Mathematics",
  topic: "Multiplication",
  skill: "WordProblems",
};

export interface ModeSelectionProps {
  childSession: ChildSession;
}

export function ModeSelection({ childSession }: ModeSelectionProps) {
  const navigate = useNavigate();
  const startSession = useStartSession();
  const [pendingMode, setPendingMode] = useState<LearningMode | null>(null);

  const handleSelect = (info: ModeInfo) => {
    setPendingMode(info.mode);
    startSession.mutate(
      {
        child_id: childSession.child_id,
        mode: info.mode,
        ...DEFAULT_START,
      },
      {
        onSuccess: (session) => navigate(problemPath(session.id)),
        onError: () => setPendingMode(null),
      },
    );
  };

  return (
    <PageShell>
      <div className="mb-6 space-y-3 text-center">
        <Greeting nickname={childSession.nickname} />
        <p className="text-lg text-slate-600">
          What would you like to do today?
        </p>
        {/* Placeholder progress indicator — a friendly "keep going!" nudge.
            Real per-child progress is surfaced once dashboards land. */}
        <ProgressBar
          value={0.3}
          label="Today's thinking streak"
          className="mx-auto max-w-sm"
        />
      </div>

      <div className="space-y-4">
        {MODES.map((info) => (
          <ModeCard
            key={info.mode}
            info={info}
            onSelect={handleSelect}
            disabled={startSession.isPending}
            loading={startSession.isPending && pendingMode === info.mode}
          />
        ))}

        {startSession.isError && (
          <Callout tone="warning">
            We couldn't start that just yet. Let's give it another try.
          </Callout>
        )}
      </div>
    </PageShell>
  );
}
