"""Learning objectives based on Bloom's Cognitive Taxonomy (V1.7)."""

from enum import Enum

from pydantic import BaseModel, Field


class BloomTaxonomyLevel(str, Enum):
    """Bloom's Taxonomy cognitive progression levels."""

    RECALL = "RECALL"  # Level 1: Syntax, keywords, terminology recall
    UNDERSTAND = "UNDERSTAND"  # Level 2: Explain behavior, interpret output
    APPLY = "APPLY"  # Level 3: Write code, use functions and structures
    ANALYZE = "ANALYZE"  # Level 4: Debug errors, identify performance trade-offs
    CREATE = "CREATE"  # Level 5: Synthesize modules, design architectures


class ConceptObjective(BaseModel):
    """Specific measurable learning objective mapped to Bloom's Taxonomy."""

    concept_id: str
    level: BloomTaxonomyLevel
    description: str


class ObjectiveMasteryProfile(BaseModel):
    """Tracks learner proficiency across distinct cognitive taxonomy dimensions."""

    user_id: str
    concept_id: str
    recall_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    understand_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    apply_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    analyze_mastery: float = Field(ge=0.0, le=1.0, default=0.0)

    @property
    def theory_mastery(self) -> float:
        """Average of recall and understanding scores."""
        return round((self.recall_mastery + self.understand_mastery) / 2.0, 3)

    @property
    def application_mastery(self) -> float:
        """Average of apply and analyze scores."""
        return round((self.apply_mastery + self.analyze_mastery) / 2.0, 3)

    @property
    def theory_vs_application_gap(self) -> float:
        """Gap between theoretical understanding and practical application ability.

        Positive values indicate learner knows definitions but struggles to apply them.
        """
        return round(self.theory_mastery - self.application_mastery, 3)
