"""Evidence weighting and multidimensional mastery calculation engine (V2.2)."""

from dataclasses import dataclass
from enum import Enum

from app.learner.mastery import clamp


class EvidenceLevel(str, Enum):
    """Activity evidence confidence tiers."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


ACTIVITY_EVIDENCE_WEIGHTS: dict[str, tuple[float, EvidenceLevel]] = {
    "lesson_viewed": (0.10, EvidenceLevel.LOW),
    "flashcard": (0.20, EvidenceLevel.LOW),
    "true_false": (0.30, EvidenceLevel.MEDIUM),
    "mcq": (0.35, EvidenceLevel.MEDIUM),
    "short_answer": (0.55, EvidenceLevel.HIGH),
    "coding_exercise": (0.85, EvidenceLevel.VERY_HIGH),
    "project": (1.00, EvidenceLevel.VERY_HIGH),
}


@dataclass
class RichMasteryUpdateResult:
    """Encapsulates multidimensional mastery updates."""

    overall_mastery: float
    recall_mastery: float
    application_mastery: float
    analysis_mastery: float
    confidence: float
    stability: float
    evidence_score: float
    delta_overall: float


def get_activity_weight(activity_type: str) -> float:
    """Retrieve normalized evidence weight for an activity type."""
    weight_info = ACTIVITY_EVIDENCE_WEIGHTS.get(activity_type.lower())
    return weight_info[0] if weight_info else 0.35


def compute_weighted_evidence(
    is_correct: bool,
    activity_type: str = "mcq",
    difficulty: float = 0.5,
    response_time_ms: float | None = None,
    self_reported_confidence: float | None = None,
) -> float:
    """Compute normalized evidence score adjusted by activity format weight."""
    diff_clamped = clamp(difficulty)
    act_weight = get_activity_weight(activity_type)

    if is_correct:
        base_evidence = 0.65 + (diff_clamped * 0.35)
        if response_time_ms is not None and response_time_ms < 6000:
            base_evidence += 0.05
        if self_reported_confidence is not None and self_reported_confidence >= 0.75:
            base_evidence += 0.03
    else:
        base_evidence = 0.05 + (diff_clamped * 0.15)
        if self_reported_confidence is not None and self_reported_confidence >= 0.75:
            base_evidence -= 0.05

    # Scale evidence by activity weight
    return clamp(base_evidence * (0.5 + 0.5 * act_weight))


def calculate_rich_mastery_step(
    overall_mastery: float,
    recall_mastery: float,
    application_mastery: float,
    analysis_mastery: float,
    confidence: float,
    stability: float,
    is_correct: bool,
    activity_type: str = "mcq",
    difficulty: float = 0.5,
    response_time_ms: float | None = None,
    self_reported_confidence: float | None = None,
) -> RichMasteryUpdateResult:
    """Compute multidimensional updates across recall, application, and analysis."""
    evidence = compute_weighted_evidence(
        is_correct=is_correct,
        activity_type=activity_type,
        difficulty=difficulty,
        response_time_ms=response_time_ms,
        self_reported_confidence=self_reported_confidence,
    )
    weight = get_activity_weight(activity_type)

    # 1. Update overall mastery
    new_overall = round(clamp((1.0 - weight) * overall_mastery + weight * evidence), 3)

    # 2. Update specific cognitive dimensions based on activity type
    new_recall = recall_mastery
    new_app = application_mastery
    new_analysis = analysis_mastery

    if activity_type in ("flashcard", "mcq", "true_false"):
        new_recall = round(clamp((1.0 - 0.40) * recall_mastery + 0.40 * evidence), 3)
    elif activity_type in ("short_answer", "coding_exercise"):
        new_app = round(clamp((1.0 - 0.45) * application_mastery + 0.45 * evidence), 3)
    elif activity_type in ("scenario", "project"):
        new_analysis = round(clamp((1.0 - 0.50) * analysis_mastery + 0.50 * evidence), 3)

    # 3. Update stability
    stability_delta = 0.20 if is_correct else -0.15
    new_stability = round(max(0.1, stability + stability_delta), 3)

    # 4. Update confidence
    conf_gain = 0.10 * weight
    new_conf = round(clamp(confidence + (conf_gain if is_correct else -0.05)), 3)

    return RichMasteryUpdateResult(
        overall_mastery=new_overall,
        recall_mastery=new_recall,
        application_mastery=new_app,
        analysis_mastery=new_analysis,
        confidence=new_conf,
        stability=new_stability,
        evidence_score=round(evidence, 3),
        delta_overall=round(new_overall - overall_mastery, 3),
    )
