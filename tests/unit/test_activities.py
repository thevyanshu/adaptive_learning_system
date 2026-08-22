"""Unit tests for ActivitySelector and activity type mapping (V2.4)."""

from app.curriculum.activities import ActivitySelector, ActivityType


def test_activity_selector_misconception_routes_to_worked_example():
    """Test that existing misconceptions trigger worked examples."""
    act = ActivitySelector.select_optimal_activity(misconception_count=2)
    assert act.activity_type == ActivityType.WORKED_EXAMPLE
    assert act.target_dimension == "remediation"


def test_activity_selector_low_recall_routes_to_flashcards():
    """Test that low recall triggers flashcard activities."""
    act = ActivitySelector.select_optimal_activity(recall_mastery=0.25, confidence=0.30)
    assert act.activity_type == ActivityType.FLASHCARD
    assert act.target_dimension == "recall"


def test_activity_selector_theory_application_gap_routes_to_coding():
    """Test that high recall but low application triggers coding exercises."""
    act = ActivitySelector.select_optimal_activity(recall_mastery=0.75, application_mastery=0.30)
    assert act.activity_type == ActivityType.CODING_EXERCISE
    assert act.target_dimension == "application"


def test_activity_selector_high_mastery_routes_to_scenario():
    """Test that high mastery triggers scenarios or mini-projects."""
    act = ActivitySelector.select_optimal_activity(
        recall_mastery=0.85, application_mastery=0.75, analysis_mastery=0.40
    )
    assert act.activity_type == ActivityType.SCENARIO
    assert act.target_dimension == "analysis"
