/**
 * TypeScript types mirroring the backend's Pydantic DTOs and enums.
 *
 * These are hand-written to match `backend/app/domain/*` and
 * `backend/app/learning_engine/user/models.py` exactly. The wire values of the
 * enums match the backend string values (e.g. ProblemKind "MathNumeric"), so
 * payloads round-trip without translation.
 *
 * Note: the backend serialises `HintLevel` (an IntEnum) as its integer value,
 * so `HintPayload.level` is a number 0..4. All other enums serialise as their
 * string values.
 */

// ---------------------------------------------------------------------------
// Enums (string-valued, matching backend wire values)
// ---------------------------------------------------------------------------

export const LearningMode = {
  Solve: "Solve",
  Explore: "Explore",
  Challenge: "Challenge",
} as const;
export type LearningMode = (typeof LearningMode)[keyof typeof LearningMode];

export const SessionResult = {
  InProgress: "InProgress",
  SolvedIndependently: "SolvedIndependently",
  SolvedWithHints: "SolvedWithHints",
  NeededSolution: "NeededSolution",
  Abandoned: "Abandoned",
} as const;
export type SessionResult = (typeof SessionResult)[keyof typeof SessionResult];

export const AttemptEvaluation = {
  Correct: "CORRECT",
  PartiallyCorrect: "PARTIALLY_CORRECT",
  Incorrect: "INCORRECT",
  Unclear: "UNCLEAR",
  NoAttempt: "NO_ATTEMPT",
} as const;
export type AttemptEvaluation =
  (typeof AttemptEvaluation)[keyof typeof AttemptEvaluation];

export const ProblemKind = {
  MathNumeric: "MathNumeric",
  MultipleChoice: "MultipleChoice",
  Structured: "Structured",
  OpenEnded: "OpenEnded",
} as const;
export type ProblemKind = (typeof ProblemKind)[keyof typeof ProblemKind];

export const ExploreKind = {
  GuidingQuestion: "GuidingQuestion",
  FactualAnswer: "FactualAnswer",
  SafeEscalation: "SafeEscalation",
} as const;
export type ExploreKind = (typeof ExploreKind)[keyof typeof ExploreKind];

/**
 * Progressive hint levels. Serialised by the backend as the integer 0..4.
 * The named members document what each level means to the child-facing UI.
 */
export const HintLevel = {
  H0Encourage: 0,
  H1Recall: 1,
  H2Concept: 2,
  H3ConcreteStep: 3,
  H4GuidedSolution: 4,
} as const;
export type HintLevel = (typeof HintLevel)[keyof typeof HintLevel];

export const StrengthLabel = {
  Strong: "Strong",
  Improving: "Improving",
  NeedsPractice: "Needs practice",
  JustStarting: "Just starting",
} as const;
export type StrengthLabel = (typeof StrengthLabel)[keyof typeof StrengthLabel];

/** The three subjects the MVP supports (Req 2.3). */
export const ALLOWED_SUBJECTS = ["Mathematics", "Science", "Logic"] as const;
export type Subject = (typeof ALLOWED_SUBJECTS)[number];

// ---------------------------------------------------------------------------
// User Service — auth & profiles
// ---------------------------------------------------------------------------

export interface ParentAccount {
  id: string;
  email: string;
  created_at: string;
}

export interface AuthToken {
  access_token: string;
  token_type: string;
  expires_at: string;
  parent_id: string;
}

export interface ChildProfile {
  id: string;
  parent_id: string;
  nickname: string;
  age: number;
  grade: number;
  preferred_subjects: string[];
}

export interface ChildSession {
  child_id: string;
  parent_id: string;
  nickname: string;
  session_token: string;
  expires_at: string;
}

export interface RegisterParentRequest {
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface CreateChildProfileRequest {
  nickname: string;
  age: number;
  grade: number;
  preferred_subjects: string[];
}

// ---------------------------------------------------------------------------
// Learning Service — problems, sessions, attempts
// ---------------------------------------------------------------------------

export interface HintTemplate {
  level: HintLevel;
  text: string;
}

export interface Problem {
  id: string;
  kind: ProblemKind;
  subject: string;
  topic: string;
  skill: string;
  text: string;
  canonical_answer: string;
  choices: string[] | null;
  difficulty: number;
  hint_templates: HintTemplate[];
}

export interface Attempt {
  attempt_number: number;
  child_response: string;
  evaluation: AttemptEvaluation;
  confidence: number;
  hint_provided: HintLevel | null;
  timestamp: string;
}

export interface LearningSession {
  id: string;
  child_id: string;
  mode: LearningMode;
  subject: string;
  topic: string;
  skill: string;
  problem: Problem;
  expected_answer: string;
  attempts: Attempt[];
  hints_used: number;
  current_hint_level: HintLevel;
  consecutive_failures: number;
  final_result: SessionResult;
  explanation: string | null;
  difficulty: number;
  started_at: string;
  completed_at: string | null;
}

export interface StartSessionRequest {
  child_id: string;
  mode: LearningMode;
  subject: string;
  topic: string;
  skill: string;
}

export interface HintPayload {
  level: HintLevel;
  text: string;
}

export interface AttemptResult {
  evaluation: AttemptEvaluation;
  solved: boolean;
  attempt_number: number;
  session_result: SessionResult;
  hint: HintPayload | null;
}

export interface SubmitAttemptRequest {
  child_response: string;
}

export interface ExplanationResult {
  understanding_score: number;
  feedback: string;
  can_try_another: boolean;
}

export interface SubmitExplanationRequest {
  child_explanation: string;
}

// ---------------------------------------------------------------------------
// Explore mode
// ---------------------------------------------------------------------------

export interface ExploreChildContext {
  age?: number | null;
  grade?: number | null;
  subject?: string | null;
  topic?: string | null;
}

export interface ExploreRequest {
  question: string;
  child_context?: ExploreChildContext | null;
}

export interface ExploreResponse {
  kind: ExploreKind;
  text: string;
  llm_called: boolean;
}

// ---------------------------------------------------------------------------
// Parent dashboard (Req 12)
// ---------------------------------------------------------------------------

export interface DashboardOverview {
  problems_attempted: number;
  solved_independently: number;
  solved_with_hints: number;
  needed_solution: number;
  independent_solve_rate: number;
}

export interface TopicProgressView {
  topic: string;
  solved_independently: number;
  solved_with_hints: number;
  needed_solution: number;
  explanation_success: number;
  total_solved: number;
  strength: StrengthLabel;
}

export interface SubjectProgressView {
  subject: string;
  solved_independently: number;
  solved_with_hints: number;
  needed_solution: number;
  total_solved: number;
  independent_solve_rate: number;
  strength: StrengthLabel;
  topics: TopicProgressView[];
}

export interface RecentActivityItem {
  session_id: string;
  subject: string;
  topic: string;
  mode: LearningMode;
  result: SessionResult;
  occurred_at: string;
}

export interface DashboardResponse {
  parent_id: string;
  child_id: string | null;
  overview: DashboardOverview;
  subjects: SubjectProgressView[];
  recent_activity: RecentActivityItem[];
}
