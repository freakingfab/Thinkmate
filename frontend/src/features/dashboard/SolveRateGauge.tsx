/**
 * Independent-solve-rate gauge.
 *
 * Shows how often the child reaches the answer on their own, as a supportive
 * behaviour indicator (Req 12.1, 12.3) — explicitly *not* an intelligence score
 * or ranking. The caption reinforces that this reflects growing independence,
 * and that hints are a healthy part of learning.
 */

import { ProgressBar } from "@/components";
import { formatRate } from "@/features/dashboard/labels";

export interface SolveRateGaugeProps {
  /** Independent solve rate in [0, 1]. */
  rate: number;
  /** Whether the child has solved anything yet (drives the empty caption). */
  hasSolved: boolean;
}

export function SolveRateGauge({ rate, hasSolved }: SolveRateGaugeProps) {
  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between">
        <span className="font-display font-bold text-slate-700">
          Solving independently
        </span>
        <span className="text-2xl font-extrabold text-brand-700">
          {formatRate(rate)}
        </span>
      </div>
      <ProgressBar value={rate} colorClassName="bg-grass-500" />
      <p className="text-sm text-slate-500">
        {hasSolved
          ? "How often problems are solved without needing the full walkthrough. Hints are a healthy part of learning — this just shows growing independence over time."
          : "Once your child starts solving problems, you'll see how their independence grows here."}
      </p>
    </div>
  );
}
