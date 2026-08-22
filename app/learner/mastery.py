"""Deterministic mastery calculation algorithms and learner state transition rules."""

from dataclasses import dataclass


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

    @property
    def previous_mastery(self) -> float:
        """Computed previous mastery before this update."""
        return round(self.new_mastery - self.delta_mastery, 3)


def clamp(val: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """Clamp a floating point value between min_val and max_val."""
    return max(min_val, min(val, max_val))


def compute_evidence(is_correct: bool, difficulty: float = 0.5) -> float:
    """Compute normalized evidence score for an assessment response.

    Args:
        is_correct: Whether the learner's response was correct.
        difficulty: Normalized difficulty of the question/concept (0.0 to 1.0).

    Returns:
        Evidence score between 0.0 and 1.0.
    """
    if is_correct:
        # Solving harder questions yields higher positive evidence
        return clamp(0.7 + (difficulty * 0.3))
    else:
        # Failing easier questions yields stronger negative penalty
        return clamp(0.0 + (difficulty * 0.15))


def calculate_new_mastery(
    previous_mastery: float,
    evidence: float,
    weight: float = 0.3,
) -> float:
    """Update mastery using deterministic exponential moving average.

    Formula:
        new_mastery = clamp((1.0 - weight) * previous_mastery + weight * evidence)

    Args:
        previous_mastery: Current estimated mastery (0.0 to 1.0).
        evidence: Evidence score from current interaction (0.0 to 1.0).
        weight: Learning rate / evidence weight (default 0.3).
    """
    new_mastery = (1.0 - weight) * previous_mastery + weight * evidence
    return round(clamp(new_mastery), 3)


def calculate_new_confidence(previous_confidence: float, attempt_count: int) -> float:
    """Calculate statistical confidence based on observation sample size and previous confidence."""
    base = max(previous_confidence, 0.30)
    growth = 0.15 * attempt_count
    return round(clamp(max(base, 0.30 + growth)), 3)


def derive_concept_status(
    mastery: float,
    attempt_count: int,
    is_learned: bool = True,
    recent_failure: bool = False,
) -> str:
    """Derive descriptive concept mastery state.

    Statuses:
        - 'unlearned': No learning or assessment interactions yet.
        - 'learning': Concept taught or low mastery (< 0.40).
        - 'practicing': Moderate mastery (0.40 <= mastery < 0.80).
        - 'mastered': High mastery (>= 0.80) with multiple verified attempts.
        - 'needs_review': Significant regression or failure after previous high mastery.
    """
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
) -> MasteryUpdateResult:
    """Perform a complete deterministic mastery update calculation."""
    evidence = compute_evidence(is_correct, difficulty)
    new_attempts = attempt_count + 1
    new_correct = correct_count + (1 if is_correct else 0)

    new_mastery = calculate_new_mastery(current_mastery, evidence, weight=0.3)
    new_confidence = calculate_new_confidence(current_confidence, new_attempts)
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
    )
