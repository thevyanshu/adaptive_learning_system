"""Unit tests for adaptive difficulty targeting and anti-oscillation dampening (V1.3)."""

from app.assessment.selector import (
    DifficultyBand,
    calculate_adaptive_target_difficulty,
    get_difficulty_band,
)


def test_difficulty_bands_classification():
    """Test difficulty band thresholds."""
    assert get_difficulty_band(0.20) == DifficultyBand.EASY
    assert get_difficulty_band(0.34) == DifficultyBand.EASY
    assert get_difficulty_band(0.35) == DifficultyBand.MEDIUM
    assert get_difficulty_band(0.69) == DifficultyBand.MEDIUM
    assert get_difficulty_band(0.70) == DifficultyBand.HARD
    assert get_difficulty_band(0.95) == DifficultyBand.HARD


def test_adaptive_difficulty_increases_on_streak():
    """Test target difficulty increases when learner has a winning streak."""
    baseline = calculate_adaptive_target_difficulty(learner_mastery=0.5, recent_correct_streak=0)
    streak = calculate_adaptive_target_difficulty(
        learner_mastery=0.5, recent_correct_streak=3, is_last_correct=True
    )
    assert streak > baseline


def test_adaptive_difficulty_decreases_on_failure():
    """Test target difficulty eases when learner answers incorrectly."""
    baseline = calculate_adaptive_target_difficulty(learner_mastery=0.5)
    failure = calculate_adaptive_target_difficulty(learner_mastery=0.5, is_last_correct=False)
    assert failure < baseline
