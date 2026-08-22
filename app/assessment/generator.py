"""LLM-based question generator producing structured assessment questions with Groq."""

import logging

from app.assessment.schemas import (
    GeneratedQuestionBatchSchema,
    GeneratedQuestionSchema,
    QuestionType,
)
from app.llm.client import GroqLLMClient

logger = logging.getLogger(__name__)

QUESTION_GENERATION_SYSTEM_PROMPT = """You are an expert curriculum and assessment designer creating high-quality computer science questions.
You generate clear, accurate, and unambiguous questions to assess learner mastery on specific concepts.

Rules:
1. For MCQ questions:
   - Provide exactly 3 or 4 plausible choices in 'options'.
   - The 'answer' field MUST exactly match one of the items in 'options'.
   - Include realistic distractors (common misunderstandings or edge cases).
2. For TRUE_FALSE questions:
   - 'options' MUST be ["True", "False"].
   - 'answer' MUST be either "True" or "False".
3. For SHORT_ANSWER questions:
   - Provide a clear question where the expected answer is a concise identifier, keyword, expression, or single output string.
   - 'options' should be empty [].
4. Set 'difficulty' as a float between 0.0 (very basic recall) and 1.0 (advanced synthesis/debugging).
5. Provide a rigorous, educational 'explanation' justifying the correct answer.
"""


class QuestionGenerator:
    """Generates structured questions for concepts using Groq LLM."""

    def __init__(self, llm_client: GroqLLMClient | None = None) -> None:
        self.client = llm_client or GroqLLMClient()

    async def generate_questions_for_concept(
        self,
        concept_name: str,
        concept_description: str,
        count: int = 3,
        target_difficulty: float = 0.5,
    ) -> list[GeneratedQuestionSchema]:
        """Generate a batch of validated assessment questions for a specific concept."""
        prompt = (
            f"Generate {count} assessment questions testing the concept '{concept_name}'.\n\n"
            f"Concept Description:\n{concept_description}\n\n"
            f"Target average difficulty: {target_difficulty:.2f} (0.0=easy, 0.5=medium, 1.0=advanced).\n"
            f"Include a mix of MCQ, True/False, or Short Answer questions."
        )

        logger.info(
            f"Requesting {count} generated questions for concept '{concept_name}' from LLM..."
        )

        batch_result = await self.client.generate_structured(
            prompt=prompt,
            response_model=GeneratedQuestionBatchSchema,
            system_prompt=QUESTION_GENERATION_SYSTEM_PROMPT,
        )

        valid_questions: list[GeneratedQuestionSchema] = []
        for q in batch_result.questions:
            # Validate options and answer alignment
            if q.type == QuestionType.MCQ:
                if not q.options or q.answer not in q.options:
                    logger.warning(
                        f"Generated MCQ rejected: answer '{q.answer}' not in options {q.options}"
                    )
                    continue
            elif q.type == QuestionType.TRUE_FALSE:
                if q.answer.lower() not in ["true", "false"]:
                    logger.warning(f"Generated True/False rejected: invalid answer '{q.answer}'")
                    continue
                q.options = ["True", "False"]

            valid_questions.append(q)

        logger.info(
            f"Successfully generated and validated {len(valid_questions)} questions for '{concept_name}'."
        )
        return valid_questions
