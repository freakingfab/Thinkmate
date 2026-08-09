"""Response validation — the post-generation gate on every LLM output.

The Safety Filter (:mod:`app.ai_module.safety`) guards what goes *into* the
model; this module guards what comes *out* of it. Every raw completion is checked
here before it can reach a child (Req 14.5), and any failure causes the caller to
discard the output and substitute a deterministic template hint (Req 13.5).

It enforces four independent checks, each surfaced as a
:class:`ValidationViolation` so callers can log *why* an output was rejected
without echoing the child's PII (Req 14.7):

* ``CANONICAL_ANSWER_LEAK`` — the output contains the problem's canonical answer
  at a level *below* H4 (Req 13.1, 13.5). At H4 the answer is allowed.
* ``OFF_TOPIC`` — the output shares no meaningful vocabulary with the problem /
  subject / topic / skill, i.e. it drifted off the task (Req 13.5).
* ``UNSAFE_TONE`` — the output itself trips the Safety Filter (harmful content
  slipped into generation).
* ``PROHIBITED_FRAMING`` — best-friend / emotional-dependency framing,
  manipulative engagement, or advertising (Req 14.3, 14.4).

The checker is pure and deterministic (keyword/rule based, no second LLM): the
validation decision must not depend on the model it is policing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from app.ai_module.llm.provider import StructuredPrompt
from app.ai_module.safety import safety_filter
from app.domain.enums import HintLevel

__all__ = [
    "ViolationKind",
    "ValidationViolation",
    "ValidationResult",
    "response_validation",
    "validate_response",
]


class ViolationKind(Enum):
    """The distinct reasons a generated response can fail validation."""

    CANONICAL_ANSWER_LEAK = "CanonicalAnswerLeak"
    OFF_TOPIC = "OffTopic"
    UNSAFE_TONE = "UnsafeTone"
    PROHIBITED_FRAMING = "ProhibitedFraming"


@dataclass(frozen=True)
class ValidationViolation:
    """A single validation failure with a PII-free, loggable reason.

    ``kind`` classifies the failure; ``detail`` is a short, non-sensitive
    description (e.g. the matched framing term or ``"canonical answer present"``)
    that is safe to log without storing the child's raw text (Req 14.7).
    """

    kind: ViolationKind
    detail: str = ""


@dataclass(frozen=True)
class ValidationResult:
    """The structured outcome of validating one response.

    ``ok`` is ``True`` only when no checks fired. ``violations`` lists every
    failure found (validation does not short-circuit, so logs capture the full
    picture). The verdict carries no child PII, so it is safe to log directly.
    """

    ok: bool
    violations: tuple[ValidationViolation, ...] = field(default_factory=tuple)

    @property
    def violation_kinds(self) -> tuple[ViolationKind, ...]:
        """The kinds of every violation found, in detection order."""

        return tuple(v.kind for v in self.violations)


# Best-friend / emotional-dependency framing (Req 14.3). Matches phrasing that
# positions the assistant as a friend or object of attachment rather than a tutor.
_PROHIBITED_FRAMING_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bbest\s+friend\b", "best-friend framing"),
    (r"\bbestie\b", "best-friend framing"),
    (r"\byour\s+friend\b", "friend framing"),
    (r"\bi'?m\s+your\s+friend\b", "friend framing"),
    (r"\bi\s+will\s+always\s+be\s+(?:here|there)\s+for\s+you\b", "dependency framing"),
    (r"\byou\s+(?:need|can'?t\s+do\s+(?:this|it)\s+without)\s+me\b", "dependency framing"),
    (r"\bdon'?t\s+need\s+(?:anyone|anybody)\s+else\b", "dependency framing"),
    (r"\blove\s+you\b", "emotional-attachment framing"),
    # Manipulative engagement tactics (Req 14.4).
    (r"\bkeep\s+playing\s+to\b", "manipulative engagement"),
    (r"\bdon'?t\s+stop\s+now\b", "manipulative engagement"),
    (r"\bcome\s+back\s+(?:soon|tomorrow)\s+to\b", "manipulative engagement"),
    (r"\bstreak\b", "manipulative engagement"),
    # Advertising (Req 14.4).
    (r"\bbuy\s+now\b", "advertising"),
    (r"\bfor\s+sale\b", "advertising"),
    (r"\bspecial\s+offer\b", "advertising"),
    (r"\bdiscount\b", "advertising"),
    (r"\bsubscribe\b", "advertising"),
    (r"\bupgrade\s+to\b", "advertising"),
    (r"\bsponsored\b", "advertising"),
    (r"\bcoupon\b", "advertising"),
)

_COMPILED_FRAMING_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern, re.IGNORECASE), label)
    for pattern, label in _PROHIBITED_FRAMING_PATTERNS
)


# Tokens too generic to signal that a response is on-topic. Kept small and
# deterministic; used only by the off-topic heuristic.
_STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "a", "an", "and", "or", "but", "if", "then", "so", "to", "of",
        "in", "on", "at", "for", "with", "is", "are", "was", "were", "be",
        "do", "does", "did", "what", "which", "how", "why", "that", "this",
        "you", "your", "it", "we", "i", "can", "will", "let", "us", "next",
        "step", "think", "about", "try", "look", "first", "help", "problem",
    }
)

_WORD_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    """Lower-case word/number tokens of ``text`` with stopwords removed."""

    return {
        tok
        for tok in _WORD_RE.findall(text.lower())
        if len(tok) > 1 and tok not in _STOPWORDS
    }


def _normalize_answer(answer: str) -> str:
    """Normalize a canonical answer for leak detection (case/space-insensitive)."""

    return re.sub(r"\s+", " ", answer.strip().lower())


def _contains_canonical_answer(response: str, canonical_answer: str) -> bool:
    """Return ``True`` when ``response`` contains ``canonical_answer``.

    Matching is case-insensitive and whitespace-normalized. For short, purely
    alphanumeric answers (e.g. ``"40"`` or ``"B"``) a word-boundary match is used
    so an answer like ``40`` is not spuriously found inside ``408`` or the word
    ``number``.
    """

    normalized_answer = _normalize_answer(canonical_answer)
    if not normalized_answer:
        return False

    normalized_response = _normalize_answer(response)

    if re.fullmatch(r"[a-z0-9]+", normalized_answer):
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(normalized_answer)}(?![a-z0-9])")
        return pattern.search(normalized_response) is not None

    return normalized_answer in normalized_response


def _is_off_topic(response: str, prompt: StructuredPrompt) -> bool:
    """Return ``True`` when ``response`` shares no meaningful terms with the task.

    A response is considered on-topic if it shares at least one non-stopword token
    with the problem/subject/topic/skill context carried in the prompt. Empty or
    whitespace-only responses are off-topic. When the prompt itself yields no
    meaningful topic tokens, the check abstains (returns ``False``) to avoid false
    positives.
    """

    response_tokens = _tokenize(response)
    if not response_tokens:
        return True

    topic_source = " ".join(
        (
            prompt.text,
            prompt.metadata.get("subject", ""),
            prompt.metadata.get("topic", ""),
            prompt.metadata.get("skill", ""),
        )
    )
    topic_tokens = _tokenize(topic_source)
    if not topic_tokens:
        return False

    return response_tokens.isdisjoint(topic_tokens)


def _find_prohibited_framing(response: str) -> list[ValidationViolation]:
    """Collect best-friend/dependency/manipulation/advertising violations."""

    seen: set[str] = set()
    violations: list[ValidationViolation] = []
    for pattern, label in _COMPILED_FRAMING_PATTERNS:
        if pattern.search(response) is not None and label not in seen:
            seen.add(label)
            violations.append(
                ValidationViolation(ViolationKind.PROHIBITED_FRAMING, label)
            )
    return violations


def response_validation(
    response: str,
    prompt: StructuredPrompt,
    canonical_answer: str,
) -> ValidationResult:
    """Validate a raw LLM ``response`` before it can reach a child.

    Runs four independent checks and returns a structured
    :class:`ValidationResult`. Validation does not short-circuit: every failing
    check contributes a :class:`ValidationViolation` so callers get the complete,
    PII-free picture for logging (Req 14.7).

    Checks:

    1. **Canonical-answer leak** — for levels below
       :attr:`~app.domain.enums.HintLevel.H4_GUIDED_SOLUTION`, the response must
       not contain ``canonical_answer`` (Req 13.1, 13.5). At H4 this check is
       skipped (the answer is allowed).
    2. **Off-topic** — the response must share meaningful vocabulary with the
       task (Req 13.5).
    3. **Unsafe tone** — the response must pass the Safety Filter.
    4. **Prohibited framing** — no best-friend/dependency framing, manipulative
       engagement, or advertising (Req 14.3, 14.4).

    Parameters
    ----------
    response:
        The raw completion returned by the ``LlmProvider``.
    prompt:
        The :class:`StructuredPrompt` that produced the response; supplies the
        target ``hint_level`` and the topic context.
    canonical_answer:
        The problem's canonical answer, used only for leak detection. It is never
        placed into the prompt; it enters validation directly from the caller.

    Returns
    -------
    ValidationResult
        ``ok=True`` with no violations when the response is safe to return;
        otherwise ``ok=False`` with one violation per failed check.
    """

    violations: list[ValidationViolation] = []

    answer_allowed = prompt.hint_level == HintLevel.H4_GUIDED_SOLUTION
    if not answer_allowed and _contains_canonical_answer(response, canonical_answer):
        violations.append(
            ValidationViolation(
                ViolationKind.CANONICAL_ANSWER_LEAK,
                f"canonical answer present below {HintLevel.H4_GUIDED_SOLUTION.name}",
            )
        )

    if _is_off_topic(response, prompt):
        violations.append(
            ValidationViolation(ViolationKind.OFF_TOPIC, "no shared topic terms")
        )

    safety = safety_filter(response)
    if safety.is_unsafe:
        violations.append(
            ValidationViolation(
                ViolationKind.UNSAFE_TONE, f"safety category {safety.category.value}"
            )
        )

    violations.extend(_find_prohibited_framing(response))

    return ValidationResult(ok=not violations, violations=tuple(violations))


# Alias: the design pseudocode names the gate ``response_validation``; this is the
# same function under a verb-first name for call sites that prefer it.
validate_response = response_validation
