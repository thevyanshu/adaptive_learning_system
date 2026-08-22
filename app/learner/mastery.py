"""Deterministic mastery calculation algorithms and learner state transition rules (V1.1)."""

import math
from dataclasses import dataclass

MODEL_VERSION = "v1.1"


@dataclass
class MasteryUpdateResult:
    """Encapsulates the result of an incremental learner state calculation."""

    new_mastery: float
    new_confidence: float
    new_status: str
    attempt_count: int
    correct_count: int
    evidence_score: float
    delta_mastery: float
    model_version: str = MODEL_VERSION

    @property
    def previous_mastery(self) -> float:
        """Computed previous mastery before this update."""
        return round(self.new_mastery - self.delta_mastery, 3)


def clamp(val: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """Clamp a floating point value between min_val and max_val."""
    return max(min_val, min(val, max_val))


def compute_evidence(
    is_correct: bool,
    difficulty: float = 0.5,
    response_time_ms: float | None = None,
    self_reported_confidence: float | None = None,
) -> float:
    """Compute normalized evidence score incorporating difficulty, response time, and confidence.

    Args:
        is_correct: Whether the learner's response was correct.
        difficulty: Normalized difficulty of the question/concept (0.0 to 1.0).
        response_time_ms: Response duration in milliseconds.
        self_reported_confidence: Self-reported confidence score (0.0 to 1.0).

    Returns:
        Evidence score between 0.0 and 1.0.
    """
    diff_clamped = clamp(difficulty)

    if is_correct:
        # Base positive evidence scaled by difficulty
        evidence = 0.70 + (diff_clamped * 0.30)

        # Fast response bonus (< 6s indicates fluent recall)
        if response_time_ms is not None and response_time_ms < 6000:
            evidence += 0.05
        # High confidence congruence bonus
        if self_reported_confidence is not None and self_reported_confidence >= 0.75:
            evidence += 0.03
    else:
        # Failing easier questions yields stronger penalty
        evidence = 0.05 + (diff_clamped * 0.15)

        # Overconfidence penalty: High self-reported confidence + wrong answer
        if self_reported_confidence is not None and self_reported_confidence >= 0.75:
            evidence -= 0.05

    return clamp(evidence)


def calculate_new_mastery(
    previous_mastery: float,
    evidence: float,
    weight: float = 0.30,
    recency_days: float = 0.0,
) -> float:
    """Update mastery using exponential moving average with recency stability decay.

    Formula:
        decayed_prev = previous_mastery * exp(-0.01 * recency_days)
        new_mastery = (1.0 - weight) * decayed_prev + weight * evidence
    """
    # Slight decay for prolonged inactivity (> 3 days)
    decay_factor = math.exp(-0.01 * max(0.0, recency_days - 3.0)) if recency_days > 3.0 else 1.0
    effective_prev = clamp(previous_mastery * decay_factor)

    new_mastery = (1.0 - weight) * effective_prev + weight * evidence
    return round(clamp(new_mastery), 3)


def calculate_new_confidence(
    previous_confidence: float,
    attempt_count: int,
    self_reported_confidence: float | None = None,
) -> float:
    """Calculate statistical confidence based on observation count and self-assessment."""
    base = max(previous_confidence, 0.30)
    growth = 0.15 * attempt_count
    stat_conf = max(base, 0.30 + growth)

    if self_reported_confidence is not None:
        # Weighted blend of empirical observation (70%) and self-confidence (30%)
        stat_conf = 0.70 * stat_conf + 0.30 * self_reported_confidence

    return round(clamp(stat_conf), 3)


def derive_concept_status(
    mastery: float,
    attempt_count: int,
    is_learned: bool = True,
    recent_failure: bool = False,
) -> str:
    """Derive descriptive concept mastery state."""
    if attempt_count == 0 and not is_learned:
        return "unlearned"

    if recent_failure and mastery < 0.60 and attempt_count >= 2:
        return "needs_review"

    if mastery >= 0.80 and attempt_count >= 2:
        return "mastered"

    if mastery >= 0.40:
        return "practicing"

    return "learning"


def evaluate_mastery_step(
    current_mastery: float,
    current_confidence: float,
    attempt_count: int,
    correct_count: int,
    is_correct: bool,
    difficulty: float = 0.5,
    response_time_ms: float | None = None,
    self_reported_confidence: float | None = None,
    recency_days: float = 0.0,
) -> MasteryUpdateResult:
    """Perform a complete deterministic V1.1 mastery update calculation."""
    evidence = compute_evidence(
        is_correct=is_correct,
        difficulty=difficulty,
        response_time_ms=response_time_ms,
        self_reported_confidence=self_reported_confidence,
    )
    new_attempts = attempt_count + 1
    new_correct = correct_count + (1 if is_correct else 0)

    new_mastery = calculate_new_mastery(
        previous_mastery=current_mastery,
        evidence=evidence,
        weight=0.30,
        recency_days=recency_days,
    )
    new_confidence = calculate_new_confidence(
        previous_confidence=current_confidence,
        attempt_count=new_attempts,
        self_reported_confidence=self_reported_confidence,
    )
    recent_failure = not is_correct and current_mastery >= 0.60

    new_status = derive_concept_status(
        mastery=new_mastery,
        attempt_count=new_attempts,
        is_learned=True,
        recent_failure=recent_failure,
    )

    delta = round(new_mastery - current_mastery, 3)

    return MasteryUpdateResult(
        new_mastery=new_mastery,
        new_confidence=new_confidence,
        new_status=new_status,
        attempt_count=new_attempts,
        correct_count=new_correct,
        evidence_score=round(evidence, 3),
        delta_mastery=delta,
        model_version=MODEL_VERSION,
    )
