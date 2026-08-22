"""Unit tests for deterministic mastery algorithms, evidence calculations, and status transitions."""

from app.learner.mastery import (
    calculate_new_confidence,
    calculate_new_mastery,
    compute_evidence,
    derive_concept_status,
    evaluate_mastery_step,
)


def test_compute_evidence():
    """Test evidence calculation for correct and incorrect answers."""
    # Correct easy question (difficulty=0.1)
    ev_easy_correct = compute_evidence(is_correct=True, difficulty=0.1)
    assert 0.70 <= ev_easy_correct <= 0.75

    # Correct hard question (difficulty=0.9)
    ev_hard_correct = compute_evidence(is_correct=True, difficulty=0.9)
    assert 0.90 <= ev_hard_correct <= 1.0
    assert ev_hard_correct > ev_easy_correct

    # Incorrect question
    ev_incorrect = compute_evidence(is_correct=False, difficulty=0.5)
    assert ev_incorrect < 0.15


def test_calculate_new_mastery():
    """Test deterministic exponential moving average mastery update."""
    # Starting from 0.0, correct answer (evidence=0.85) with weight=0.3
    # new = 0.7 * 0.0 + 0.3 * 0.85 = 0.255
    m1 = calculate_new_mastery(previous_mastery=0.0, evidence=0.85, weight=0.3)
    assert m1 == 0.255

    # Successive correct answer
    m2 = calculate_new_mastery(previous_mastery=m1, evidence=0.85, weight=0.3)
    assert m2 > m1

    # Clamping boundaries
    assert calculate_new_mastery(0.95, evidence=1.0) <= 1.0
    assert calculate_new_mastery(0.05, evidence=0.0) >= 0.0


def test_calculate_new_confidence():
    """Test confidence increase with attempt count."""
    conf1 = calculate_new_confidence(0.3, attempt_count=1)
    conf2 = calculate_new_confidence(conf1, attempt_count=2)
    conf5 = calculate_new_confidence(conf2, attempt_count=5)

    assert conf1 == 0.45
    assert conf2 == 0.60
    assert conf5 == 1.0


def test_derive_concept_status():
    """Test status state transitions."""
    assert derive_concept_status(mastery=0.0, attempt_count=0, is_learned=False) == "unlearned"
    assert derive_concept_status(mastery=0.2, attempt_count=0, is_learned=True) == "learning"
    assert derive_concept_status(mastery=0.35, attempt_count=1, is_learned=True) == "learning"
    assert derive_concept_status(mastery=0.55, attempt_count=1, is_learned=True) == "practicing"
    assert derive_concept_status(mastery=0.85, attempt_count=1, is_learned=True) == "practicing"
    assert derive_concept_status(mastery=0.85, attempt_count=2, is_learned=True) == "mastered"
    assert (
        derive_concept_status(mastery=0.50, attempt_count=3, is_learned=True, recent_failure=True)
        == "needs_review"
    )


def test_evaluate_mastery_step():
    """Test comprehensive single-step mastery evaluation."""
    res = evaluate_mastery_step(
        current_mastery=0.0,
        current_confidence=0.3,
        attempt_count=0,
        correct_count=0,
        is_correct=True,
        difficulty=0.5,
    )

    assert res.attempt_count == 1
    assert res.correct_count == 1
    assert res.new_mastery > 0.0
    assert res.delta_mastery > 0.0
    assert res.new_status == "learning" or res.new_status == "practicing"
