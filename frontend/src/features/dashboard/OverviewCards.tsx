/**
 * Overview counts for the parent dashboard (Req 12.1).
 *
 * Renders four supportive behaviour counts — problems attempted, solved
 * independently, solved with hints, and worked through together — alongside the
 * independent-solve-rate gauge. Framed as encouraging learning indicators, never
 * as an intelligence score or ranking (Req 12.3).
 */

import { Card } from "@/components";
import { SolveRateGauge } from "@/features/dashboard/SolveRateGauge";
import type { DashboardOverview } from "@/api/types";

interface StatTileProps {
  label: string;
  value: number;
  emoji: string;
  accentClassName: string;
}

function StatTile({ label, value, emoji, accentClassName }: StatTileProps) {
  return (
    <div className="rounded-2xl bg-white/70 p-4 ring-1 ring-brand-50">
      <div className="flex items-center gap-2">
        <span className={`text-xl ${accentClassName}`} aria-hidden>
          {emoji}
        </span>
        <span className="text-3xl font-extrabold text-slate-800">{value}</span>
      </div>
      <p className="mt-1 text-sm font-semibold text-slate-500">{label}</p>
    </div>
  );
}

export interface OverviewCardsProps {
  overview: DashboardOverview;
}

export function OverviewCards({ overview }: OverviewCardsProps) {
  const hasSolved =
    overview.solved_independently +
      overview.solved_with_hints +
      overview.needed_solution >
    0;

  return (
    <Card animated className="space-y-5">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatTile
          label="Problems attempted"
          value={overview.problems_attempted}
          emoji="✏️"
          accentClassName="text-brand-500"
        />
        <StatTile
          label="Solved on their own"
          value={overview.solved_independently}
          emoji="🌟"
          accentClassName="text-grass-500"
        />
        <StatTile
          label="Solved with hints"
          value={overview.solved_with_hints}
          emoji="🌱"
          accentClassName="text-brand-500"
        />
        <StatTile
          label="Worked through together"
          value={overview.needed_solution}
          emoji="🤝"
          accentClassName="text-amber-500"
        />
      </div>

      <SolveRateGauge
        rate={overview.independent_solve_rate}
        hasSolved={hasSolved}
      />
    </Card>
  );
}
