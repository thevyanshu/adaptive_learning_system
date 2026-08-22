"""Unit tests for evidence weighting across diverse activity formats (V2.2)."""

from app.learner.evidence import (
    calculate_rich_mastery_step,
    get_activity_weight,
)


def test_activity_evidence_weights_hierarchy():
    """Test that coding exercises and projects carry higher evidence weight than MCQs and lessons."""
    w_lesson = get_activity_weight("lesson_viewed")
    w_mcq = get_activity_weight("mcq")
    w_coding = get_activity_weight("coding_exercise")
    w_project = get_activity_weight("project")

    assert w_lesson < w_mcq < w_coding <= w_project


def test_multidimensional_mastery_updates():
    """Test that MCQs boost recall while coding exercises boost application mastery."""
    res_mcq = calculate_rich_mastery_step(
        overall_mastery=0.4,
        recall_mastery=0.4,
        application_mastery=0.4,
        analysis_mastery=0.4,
        confidence=0.5,
        stability=1.0,
        is_correct=True,
        activity_type="mcq",
    )
    assert res_mcq.recall_mastery > 0.4
    assert res_mcq.application_mastery == 0.4

    res_coding = calculate_rich_mastery_step(
        overall_mastery=0.4,
        recall_mastery=0.4,
        application_mastery=0.4,
        analysis_mastery=0.4,
        confidence=0.5,
        stability=1.0,
        is_correct=True,
        activity_type="coding_exercise",
    )
    assert res_coding.application_mastery > 0.4
    assert res_coding.recall_mastery == 0.4
