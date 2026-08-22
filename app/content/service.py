"""Pedagogical content generation service delivering structured educational lessons with personalized teaching context (V2.3)."""

import logging
from enum import Enum

from pydantic import BaseModel, Field

from app.llm.client import GroqLLMClient

logger = logging.getLogger(__name__)


class TeachingStrategy(str, Enum):
    """Pedagogical strategies adapted to learner cognitive state and misconceptions."""

    EXPLANATION_FIRST = "explanation_first"  # High theory / analytical learners
    WORKED_EXAMPLE = "worked_example"  # Beginners / low confidence needing code walk-throughs
    ANALOGY_FIRST = "analogy_first"  # Abstract concepts / visual intuition
    SOCRATIC = "socratic"  # Intermediate practicing learners
    PRACTICE_FIRST = "practice_first"  # High recall / low application learners


def select_teaching_strategy(
    learner_mastery: float,
    learner_confidence: float = 0.5,
    prior_misconceptions_count: int = 0,
) -> TeachingStrategy:
    """Select the optimal pedagogical strategy based on learner profile and misconception history."""
    if prior_misconceptions_count >= 1:
        return TeachingStrategy.WORKED_EXAMPLE

    if learner_mastery < 0.30:
        return (
            TeachingStrategy.ANALOGY_FIRST
            if learner_confidence < 0.50
            else TeachingStrategy.WORKED_EXAMPLE
        )
    elif learner_mastery < 0.70:
        return (
            TeachingStrategy.SOCRATIC
            if learner_confidence >= 0.60
            else TeachingStrategy.EXPLANATION_FIRST
        )
    else:
        return TeachingStrategy.PRACTICE_FIRST


class LearnerTeachingContext(BaseModel):
    """Full pedagogical context provided to the teaching engine for personalized generation."""

    concept_name: str
    concept_description: str
    overall_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    recall_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    application_mastery: float = Field(ge=0.0, le=1.0, default=0.0)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    active_misconceptions: list[str] = Field(default_factory=list)
    preferred_strategy: TeachingStrategy | None = None


LESSON_GENERATION_SYSTEM_PROMPT = """You are an expert computer science educator and tutor.
Your goal is to teach computer science concepts clearly, intuitively, and engagingly.

Structure every lesson using the following pedagogical elements:
1. Title: Clear, engaging concept title.
2. Overview: An intuitive, plain-English explanation of why this concept exists and how it works.
3. Code Example: A clean, runnable Python snippet demonstrating the concept in action with comments.
4. Real-world Analogy: A memorable everyday analogy that grounds the abstract concept.
5. Common Misconceptions: Pitfalls or beginner bugs to watch out for. Address diagnosed misconceptions explicitly if present.
6. Key Takeaway: A single crisp takeaway sentence to remember.

Tailor the depth and technical terminology to the learner's estimated mastery level and specific cognitive dimensions.
"""


class StructuredLessonSchema(BaseModel):
    """Pydantic model for structured pedagogical lesson content."""

    title: str = Field(description="Title of the lesson")
    overview: str = Field(description="Intuitive 2-3 paragraph explanation of the concept")
    code_example: str = Field(description="Runnable Python code snippet demonstrating the concept")
    analogy: str = Field(description="Real-world analogy grounding the abstract technical concept")
    common_misconceptions: str = Field(description="Frequent beginner mistakes or edge cases")
    key_takeaway: str = Field(description="One-sentence key takeaway to remember")
    strategy_used: TeachingStrategy = Field(
        default=TeachingStrategy.EXPLANATION_FIRST, description="Pedagogical strategy applied"
    )

    def to_markdown(self) -> str:
        """Render the structured lesson as formatted GitHub-style markdown."""
        return (
            f"# {self.title}\n\n"
            f"*[Strategy: {self.strategy_used.value.replace('_', ' ').title()}]*\n\n"
            f"## Overview\n{self.overview}\n\n"
            f"## Code in Action\n```python\n{self.code_example}\n```\n\n"
            f"## Intuition & Analogy\n> {self.analogy}\n\n"
            f"## Common Pitfalls & Clarifications\n{self.common_misconceptions}\n\n"
            f"**Key Takeaway:** {self.key_takeaway}\n"
        )


class ContentService:
    """Service providing on-demand pedagogical lesson generation using Groq LLM with personalized context."""

    def __init__(self, llm_client: GroqLLMClient | None = None) -> None:
        self.llm_client = llm_client or GroqLLMClient()

    async def generate_lesson(
        self,
        concept_name: str,
        concept_description: str,
        learner_mastery: float = 0.0,
        learner_confidence: float = 0.5,
        prior_misconceptions_count: int = 0,
        strategy_override: TeachingStrategy | None = None,
    ) -> StructuredLessonSchema:
        """Generate a structured lesson with adaptive strategy."""
        context = LearnerTeachingContext(
            concept_name=concept_name,
            concept_description=concept_description,
            overall_mastery=learner_mastery,
            confidence=learner_confidence,
            preferred_strategy=strategy_override,
        )
        return await self.generate_personalized_lesson(context)

    async def generate_personalized_lesson(
        self,
        context: LearnerTeachingContext,
    ) -> StructuredLessonSchema:
        """Generate a deeply personalized lesson addressing specific cognitive gaps and active misconceptions."""
        strategy = context.preferred_strategy or select_teaching_strategy(
            learner_mastery=context.overall_mastery,
            learner_confidence=context.confidence,
            prior_misconceptions_count=len(context.active_misconceptions),
        )

        misc_text = (
            f"\nKnown Active Misconceptions to Address: {', '.join(context.active_misconceptions)}"
            if context.active_misconceptions
            else ""
        )

        prompt = (
            f"Concept: {context.concept_name}\n"
            f"Description: {context.concept_description}\n"
            f"Learner Overall Mastery: {context.overall_mastery:.2f} (0.0 to 1.0)\n"
            f"Recall Mastery: {context.recall_mastery:.2f} | Application Mastery: {context.application_mastery:.2f}\n"
            f"Pedagogical Strategy: {strategy.value}{misc_text}\n\n"
            f"Generate a personalized lesson addressing these specific learning parameters."
        )

        logger.info(
            f"Generating personalized lesson for '{context.concept_name}' (strategy={strategy.value}, mastery={context.overall_mastery:.2f})..."
        )

        try:
            lesson = await self.llm_client.generate_structured(
                prompt=prompt,
                response_model=StructuredLessonSchema,
                system_prompt=LESSON_GENERATION_SYSTEM_PROMPT,
            )
            lesson.strategy_used = strategy
            return lesson
        except Exception as exc:
            logger.error(
                f"LLM lesson generation failed: {exc}. Using structured fallback template."
            )
            return StructuredLessonSchema(
                title=f"Understanding {context.concept_name}",
                overview=f"{context.concept_name} is a fundamental concept in Python: {context.concept_description}.",
                code_example=f"# Example demonstrating {context.concept_name}\nprint('Learning {context.concept_name}')",
                analogy=f"Think of {context.concept_name} as a fundamental building block in code architecture.",
                common_misconceptions=(
                    f"Watch out for: {', '.join(context.active_misconceptions)}"
                    if context.active_misconceptions
                    else f"Be careful with syntax and scope when working with {context.concept_name}."
                ),
                key_takeaway=f"{context.concept_name} enables clean, modular, and efficient programming.",
                strategy_used=strategy,
            )
