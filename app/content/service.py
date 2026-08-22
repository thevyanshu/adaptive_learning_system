"""Pedagogical content generation service delivering structured educational lessons."""

import logging

from pydantic import BaseModel, Field

from app.llm.client import GroqLLMClient

logger = logging.getLogger(__name__)

LESSON_GENERATION_SYSTEM_PROMPT = """You are an expert computer science educator and tutor.
Your goal is to teach computer science concepts clearly, intuitively, and engagingly.

Structure every lesson using the following pedagogical elements:
1. Title: Clear, engaging concept title.
2. Overview: An intuitive, plain-English explanation of why this concept exists and how it works.
3. Code Example: A clean, runnable Python snippet demonstrating the concept in action with comments.
4. Real-world Analogy: A memorable everyday analogy that grounds the abstract concept.
5. Common Misconceptions: Pitfalls or beginner bugs to watch out for.
6. Key Takeaway: A single crisp takeaway sentence to remember.

Tailor the depth and technical terminology to the learner's estimated mastery level (0.0=complete beginner, 0.5=intermediate, 0.8=advanced).
"""


class StructuredLessonSchema(BaseModel):
    """Pydantic model for structured pedagogical lesson content."""

    title: str = Field(description="Title of the lesson")
    overview: str = Field(description="Intuitive 2-3 paragraph explanation of the concept")
    code_example: str = Field(description="Runnable Python code snippet demonstrating the concept")
    analogy: str = Field(description="Real-world analogy grounding the abstract technical concept")
    common_misconceptions: str = Field(description="Frequent beginner mistakes or edge cases")
    key_takeaway: str = Field(description="One-sentence key takeaway to remember")

    def to_markdown(self) -> str:
        """Render the structured lesson as formatted GitHub-style markdown."""
        return (
            f"# {self.title}\n\n"
            f"## Overview\n{self.overview}\n\n"
            f"## Code in Action\n```python\n{self.code_example}\n```\n\n"
            f"## Intuition & Analogy\n> {self.analogy}\n\n"
            f"## Common Pitfalls\n{self.common_misconceptions}\n\n"
            f"**Key Takeaway:** {self.key_takeaway}\n"
        )


class ContentService:
    """Service providing on-demand pedagogical lesson generation using Groq LLM."""

    def __init__(self, llm_client: GroqLLMClient | None = None) -> None:
        self.llm_client = llm_client or GroqLLMClient()

    async def generate_lesson(
        self,
        concept_name: str,
        concept_description: str,
        learner_mastery: float = 0.0,
    ) -> StructuredLessonSchema:
        """Generate a personalized, structured educational lesson for a concept."""
        prompt = (
            f"Concept: {concept_name}\n"
            f"Description: {concept_description}\n"
            f"Learner Current Mastery: {learner_mastery:.2f} (0.0 to 1.0)\n\n"
            f"Generate a complete, structured pedagogical lesson."
        )

        logger.info(
            f"Generating pedagogical lesson for '{concept_name}' (mastery={learner_mastery:.2f})..."
        )

        try:
            lesson = await self.llm_client.generate_structured(
                prompt=prompt,
                response_model=StructuredLessonSchema,
                system_prompt=LESSON_GENERATION_SYSTEM_PROMPT,
            )
            return lesson
        except Exception as exc:
            logger.error(
                f"LLM lesson generation failed: {exc}. Using structured fallback template."
            )
            return StructuredLessonSchema(
                title=f"Understanding {concept_name}",
                overview=f"{concept_name} is a fundamental concept in Python: {concept_description}.",
                code_example=f"# Example demonstrating {concept_name}\nprint('Learning {concept_name}')",
                analogy=f"Think of {concept_name} as a fundamental building block in code architecture.",
                common_misconceptions=f"Be careful with syntax and scope when working with {concept_name}.",
                key_takeaway=f"{concept_name} enables clean, modular, and efficient programming.",
            )
