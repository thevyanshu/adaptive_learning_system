"""Unit tests for LearnerConfidenceCalibration and Brier score metrics."""

from app.learner.calibration import calculate_calibration


def test_perfect_calibration():
    """Test perfect calibration where confidence matches accuracy."""
    # 1.0 confidence on correct, 0.0 confidence on incorrect
    preds = [(1.0, True), (1.0, True), (0.0, False), (0.0, False)]
    cal = calculate_calibration(preds)
    assert cal.brier_score == 0.0
    assert cal.calibration_error == 0.0
    assert cal.calibration_bias == "CALIBRATED"


def test_overconfidence_detection():
    """Test detecting overconfident learner (high confidence on wrong answers)."""
    preds = [(0.90, False), (0.85, False), (0.95, True)]
    cal = calculate_calibration(preds)
    assert cal.overconfidence_count == 2
    assert cal.calibration_bias == "OVERCONFIDENT"
    assert cal.brier_score > 0.40


def test_underconfidence_detection():
    """Test detecting underconfident learner (low confidence on correct answers)."""
    preds = [(0.20, True), (0.30, True), (0.10, True)]
    cal = calculate_calibration(preds)
    assert cal.underconfidence_count == 3
    assert cal.calibration_bias == "UNDERCONFIDENT"
