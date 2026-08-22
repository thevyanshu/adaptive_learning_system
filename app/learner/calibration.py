"""Metacognitive confidence calibration model and Brier accuracy metrics."""

from pydantic import BaseModel


class LearnerConfidenceCalibration(BaseModel):
    """Metacognitive calibration metrics evaluating self-assessment accuracy."""

    total_predictions: int = 0
    brier_score: float = 0.0
    mean_confidence: float = 0.0
    mean_accuracy: float = 0.0
    calibration_error: float = 0.0
    overconfidence_count: int = 0
    underconfidence_count: int = 0
    calibration_bias: str = "CALIBRATED"  # "OVERCONFIDENT", "UNDERCONFIDENT", "CALIBRATED"


def calculate_calibration(
    predictions: list[tuple[float, bool]],
) -> LearnerConfidenceCalibration:
    """Calculate Brier score, calibration error, and bias from a list of (confidence, is_correct) pairs.

    confidence is expected in range [0.0, 1.0].
    is_correct is boolean.
    """
    if not predictions:
        return LearnerConfidenceCalibration()

    n = len(predictions)
    total_brier = 0.0
    total_conf = 0.0
    total_correct = 0
    overconfident = 0
    underconfident = 0

    for conf, is_correct in predictions:
        conf_clamped = min(1.0, max(0.0, conf))
        outcome = 1.0 if is_correct else 0.0

        # Brier score: (f - o)^2
        total_brier += (conf_clamped - outcome) ** 2
        total_conf += conf_clamped
        if is_correct:
            total_correct += 1

        # Overconfidence: High confidence (>= 0.70) but incorrect
        if conf_clamped >= 0.70 and not is_correct:
            overconfident += 1
        # Underconfidence: Low confidence (<= 0.40) but correct
        elif conf_clamped <= 0.40 and is_correct:
            underconfident += 1

    mean_conf = round(total_conf / n, 3)
    mean_acc = round(total_correct / n, 3)
    cal_err = round(abs(mean_conf - mean_acc), 3)
    brier = round(total_brier / n, 3)

    if mean_conf - mean_acc > 0.15:
        bias = "OVERCONFIDENT"
    elif mean_acc - mean_conf > 0.15:
        bias = "UNDERCONFIDENT"
    else:
        bias = "CALIBRATED"

    return LearnerConfidenceCalibration(
        total_predictions=n,
        brier_score=brier,
        mean_confidence=mean_conf,
        mean_accuracy=mean_acc,
        calibration_error=cal_err,
        overconfidence_count=overconfident,
        underconfidence_count=underconfident,
        calibration_bias=bias,
    )
