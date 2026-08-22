"""Unit tests for Bloom's Taxonomy cognitive progression and gap detection (V1.7)."""

from app.curriculum.taxonomy import (
    BloomTaxonomyLevel,
    ObjectiveMasteryProfile,
)


def test_bloom_taxonomy_levels():
    """Test BloomTaxonomyLevel enum values."""
    assert BloomTaxonomyLevel.RECALL.value == "RECALL"
    assert BloomTaxonomyLevel.UNDERSTAND.value == "UNDERSTAND"
    assert BloomTaxonomyLevel.APPLY.value == "APPLY"
    assert BloomTaxonomyLevel.ANALYZE.value == "ANALYZE"
    assert BloomTaxonomyLevel.CREATE.value == "CREATE"


def test_theory_vs_application_gap_detection():
    """Test detecting theory-vs-application gaps where learner knows definitions but struggles to code."""
    profile = ObjectiveMasteryProfile(
        user_id="user-1",
        concept_id="concept-1",
        recall_mastery=0.90,
        understand_mastery=0.80,  # theory average = 0.85
        apply_mastery=0.30,
        analyze_mastery=0.20,  # application average = 0.25
    )

    assert profile.theory_mastery == 0.85
    assert profile.application_mastery == 0.25
    assert profile.theory_vs_application_gap == 0.60  # Large positive gap
