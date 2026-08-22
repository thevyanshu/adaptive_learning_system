"""Unit tests for adaptive teaching strategies (V1.8)."""

from app.content.service import TeachingStrategy, select_teaching_strategy


def test_select_teaching_strategy_prior_misconceptions():
    """Test that frequent misconceptions trigger worked examples strategy."""
    strategy = select_teaching_strategy(
        learner_mastery=0.4,
        learner_confidence=0.5,
        prior_misconceptions_count=3,
    )
    assert strategy == TeachingStrategy.WORKED_EXAMPLE


def test_select_teaching_strategy_beginner_low_confidence():
    """Test that beginner with low confidence receives analogy first strategy."""
    strategy = select_teaching_strategy(
        learner_mastery=0.1,
        learner_confidence=0.3,
        prior_misconceptions_count=0,
    )
    assert strategy == TeachingStrategy.ANALOGY_FIRST


def test_select_teaching_strategy_advanced_practice_first():
    """Test that advanced learner receives practice-first strategy."""
    strategy = select_teaching_strategy(
        learner_mastery=0.85,
        learner_confidence=0.8,
        prior_misconceptions_count=0,
    )
    assert strategy == TeachingStrategy.PRACTICE_FIRST
