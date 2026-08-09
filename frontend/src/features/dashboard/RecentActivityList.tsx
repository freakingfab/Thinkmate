/**
 * Recent activity feed (Req 12.2).
 *
 * Lists the child's most recent learning sessions with warm, non-evaluative
 * result phrasing ("Solved on their own", "Worked through it together"). It is
 * a timeline of learning behaviour, never a ranked scoreboard (Req 12.3).
 */

import { Card } from "@/components";
import {
  formatActivityTime,
  modeLabel,
  sessionResultCopy,
} from "@/features/dashboard/labels";
import type { RecentActivityItem } from "@/api/types";

function ActivityRow({ item }: { item: RecentActivityItem }) {
  const result = sessionResultCopy(item.result);
  return (
    <li className="flex items-center gap-3 rounded-2xl bg-white/70 px-4 py-3 ring-1 ring-brand-50">
      <span className="text-2xl" aria-hidden>
        {result.emoji}
      </span>
      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold text-slate-700">
          {item.subject} · {item.topic}
        </p>
        <p className="text-sm text-slate-400">
          {modeLabel(item.mode)} · {formatActivityTime(item.occurred_at)}
        </p>
      </div>
      <span
        className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${result.className}`}
      >
        {result.label}
      </span>
    </li>
  );
}

export interface RecentActivityListProps {
  items: RecentActivityItem[];
}

export function RecentActivityList({ items }: RecentActivityListProps) {
  return (
    <Card animated className="space-y-4">
      <div>
        <h2 className="font-display text-xl font-bold text-slate-800">
          Recent activity
        </h2>
        <p className="text-sm text-slate-500">
          The latest things your child has been working on.
        </p>
      </div>

      {items.length === 0 ? (
        <p className="rounded-2xl bg-brand-50 px-4 py-6 text-center text-slate-500">
          No activity yet. Once your child starts a session, it'll show up here.
        </p>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => (
            <ActivityRow key={item.session_id} item={item} />
          ))}
        </ul>
      )}
    </Card>
  );
}
