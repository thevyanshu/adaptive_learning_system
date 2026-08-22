"""Unit tests for V1.1 Mastery Model updates and regression behaviors."""

from app.learner.mastery import (
    calculate_new_mastery,
    compute_evidence,
    evaluate_mastery_step,
)


def test_hard_question_higher_evidence():
    """Test that solving harder questions yields higher evidence than easier questions."""
    easy_evidence = compute_evidence(is_correct=True, difficulty=0.2)
    hard_evidence = compute_evidence(is_correct=True, difficulty=0.9)
    assert hard_evidence > easy_evidence


def test_fast_response_speed_bonus():
    """Test that fast correct responses (< 6s) receive fluency bonus."""
    slow_evidence = compute_evidence(is_correct=True, difficulty=0.5, response_time_ms=15000)
    fast_evidence = compute_evidence(is_correct=True, difficulty=0.5, response_time_ms=3000)
    assert fast_evidence > slow_evidence


def test_overconfidence_penalty_on_failure():
    """Test that high confidence + wrong answer receives a penalty adjustment."""
    humble_fail = compute_evidence(is_correct=False, difficulty=0.5, self_reported_confidence=0.3)
    arrogant_fail = compute_evidence(is_correct=False, difficulty=0.5, self_reported_confidence=0.9)
    assert arrogant_fail < humble_fail


def test_recency_inactivity_decay():
    """Test that prolonged inactivity (> 3 days) applies stability decay before update."""
    active_mastery = calculate_new_mastery(previous_mastery=0.8, evidence=0.8, recency_days=0.0)
    inactive_mastery = calculate_new_mastery(previous_mastery=0.8, evidence=0.8, recency_days=30.0)
    assert inactive_mastery < active_mastery


def test_evaluate_mastery_step_v1_version():
    """Test that evaluate_mastery_step tags model_version as v1.1."""
    res = evaluate_mastery_step(
        current_mastery=0.4,
        current_confidence=0.5,
        attempt_count=1,
        correct_count=1,
        is_correct=True,
        difficulty=0.6,
        response_time_ms=4000,
        self_reported_confidence=0.8,
    )
    assert res.model_version == "v1.1"
    assert res.new_mastery > 0.4
    assert res.delta_mastery > 0
