/**
 * Per-subject progress list (Req 12.2).
 *
 * Each subject shows an encouraging strength label (Strong / Improving / Needs
 * practice / Just starting) and a progress bar for independence, plus a gentle
 * per-topic breakdown. Strength labels are framed as *how learning is going*,
 * never as an intelligence score or ranking (Req 12.3).
 */

import { Card, ProgressBar } from "@/components";
import { formatRate, strengthStyle } from "@/features/dashboard/labels";
import type { SubjectProgressView, TopicProgressView } from "@/api/types";

function StrengthChip({ strength }: { strength: SubjectProgressView["strength"] }) {
  const style = strengthStyle(strength);
  return (
    <span
      className={`rounded-full px-3 py-1 text-sm font-semibold ${style.chipClassName}`}
    >
      {style.caption}
    </span>
  );
}

function TopicRow({ topic }: { topic: TopicProgressView }) {
  const style = strengthStyle(topic.strength);
  const denom =
    topic.solved_independently +
    topic.solved_with_hints +
    topic.needed_solution;
  const independence = denom > 0 ? topic.solved_independently / denom : 0;

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-sm">
        <span className="font-semibold text-slate-600">{topic.topic}</span>
        <span className="text-slate-400">
          {topic.total_solved} solved · {formatRate(independence)} on their own
        </span>
      </div>
      <ProgressBar value={independence} colorClassName={style.barClassName} />
    </div>
  );
}

function SubjectSection({ subject }: { subject: SubjectProgressView }) {
  const style = strengthStyle(subject.strength);
  return (
    <div className="rounded-2xl bg-white/70 p-4 ring-1 ring-brand-50">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-display text-lg font-bold text-brand-700">
          {subject.subject}
        </h3>
        <StrengthChip strength={subject.strength} />
      </div>

      <div className="mb-3 flex items-baseline justify-between text-sm text-slate-500">
        <span>{subject.total_solved} problems solved</span>
        <span>{formatRate(subject.independent_solve_rate)} independently</span>
      </div>
      <ProgressBar
        value={subject.independent_solve_rate}
        colorClassName={style.barClassName}
      />

      {subject.topics.length > 0 && (
        <div className="mt-4 space-y-3 border-t border-brand-50 pt-3">
          {subject.topics.map((topic) => (
            <TopicRow key={topic.topic} topic={topic} />
          ))}
        </div>
      )}
    </div>
  );
}

export interface SubjectProgressListProps {
  subjects: SubjectProgressView[];
}

export function SubjectProgressList({ subjects }: SubjectProgressListProps) {
  return (
    <Card animated className="space-y-4">
      <div>
        <h2 className="font-display text-xl font-bold text-slate-800">
          How each subject is going
        </h2>
        <p className="text-sm text-slate-500">
          A supportive view of learning progress — not a grade or ranking.
        </p>
      </div>

      {subjects.length === 0 ? (
        <p className="rounded-2xl bg-brand-50 px-4 py-6 text-center text-slate-500">
          No subject activity yet. Progress will appear here once your child
          starts learning.
        </p>
      ) : (
        <div className="space-y-3">
          {subjects.map((subject) => (
            <SubjectSection key={subject.subject} subject={subject} />
          ))}
        </div>
      )}
    </Card>
  );
}
