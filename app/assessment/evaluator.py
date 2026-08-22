"""Answer evaluation engine supporting deterministic MCQ/TF grading and LLM semantic evaluation."""

import logging

from app.assessment.models import Question
from app.assessment.schemas import (
    EvaluationResult,
    QuestionType,
    ShortAnswerEvaluationSchema,
)
from app.llm.client import GroqLLMClient

logger = logging.getLogger(__name__)

SHORT_ANSWER_EVAL_SYSTEM_PROMPT = """You are an objective computer science grading evaluator.
Your role is to evaluate whether a learner's short answer response is conceptually correct compared to the expected answer key.

Guidelines:
1. Accept minor typos, formatting differences, casing differences, and synonyms as long as the underlying technical meaning is correct.
2. If the question asks for a Python keyword, function name, syntax token, or value, verify that the core intent is accurate.
3. Be fair and constructive. Set is_correct to True if the answer demonstrates understanding of the concept.
4. Provide a brief 1-2 sentence educational explanation.
"""


class AssessmentEvaluator:
    """Evaluates learner responses against question answer keys."""

    def __init__(self, llm_client: GroqLLMClient | None = None) -> None:
        self.llm_client = llm_client or GroqLLMClient()

    async def evaluate_answer(
        self,
        question: Question,
        user_answer: str,
    ) -> EvaluationResult:
        """Grade a submitted answer using deterministic or LLM semantic evaluation."""
        user_clean = user_answer.strip()
        expected_clean = question.answer.strip()

        if question.type == QuestionType.MCQ.value:
            return self._evaluate_mcq(question, user_clean, expected_clean)
        elif question.type == QuestionType.TRUE_FALSE.value:
            return self._evaluate_true_false(question, user_clean, expected_clean)
        elif question.type == QuestionType.SHORT_ANSWER.value:
            return await self._evaluate_short_answer(question, user_clean, expected_clean)
        else:
            # Fallback exact string match
            is_correct = user_clean.lower() == expected_clean.lower()
            return EvaluationResult(
                is_correct=is_correct,
                score=1.0 if is_correct else 0.0,
                feedback=question.explanation
                if is_correct
                else f"Expected: {expected_clean}. {question.explanation}",
                eval_method="deterministic",
            )

    def _evaluate_mcq(
        self,
        question: Question,
        user_answer: str,
        expected_answer: str,
    ) -> EvaluationResult:
        """Deterministic evaluation of multiple choice questions."""
        # 1. Exact string match
        if user_answer.lower() == expected_answer.lower():
            return EvaluationResult(
                is_correct=True,
                score=1.0,
                feedback=f"Correct! {question.explanation}",
                eval_method="deterministic",
            )

        # 2. Check 0-based or 1-based option index selection (e.g., user typed "1" or "A")
        options = question.options or []
        for idx, opt in enumerate(options):
            if opt.strip().lower() == expected_answer.lower():
                # Expected option index found
                letter_choice = chr(65 + idx).lower()  # 'a', 'b', 'c' ...
                num_choice = str(idx + 1)  # '1', '2', '3' ...
                zero_choice = str(idx)  # '0', '1', '2' ...
                if user_answer.lower() in (letter_choice, num_choice, zero_choice):
                    return EvaluationResult(
                        is_correct=True,
                        score=1.0,
                        feedback=f"Correct! {question.explanation}",
                        eval_method="deterministic",
                    )

        return EvaluationResult(
            is_correct=False,
            score=0.0,
            feedback=f"Incorrect. The correct answer was '{expected_answer}'. {question.explanation}",
            eval_method="deterministic",
        )

    def _evaluate_true_false(
        self,
        question: Question,
        user_answer: str,
        expected_answer: str,
    ) -> EvaluationResult:
        """Deterministic evaluation of True/False questions."""
        truthy = {"true", "t", "yes", "1"}
        falsy = {"false", "f", "no", "0"}

        u_val = (
            True
            if user_answer.lower() in truthy
            else False
            if user_answer.lower() in falsy
            else None
        )
        e_val = (
            True
            if expected_answer.lower() in truthy
            else False
            if expected_answer.lower() in falsy
            else None
        )

        if u_val is not None and e_val is not None:
            is_correct = u_val == e_val
        else:
            is_correct = user_answer.lower() == expected_answer.lower()

        return EvaluationResult(
            is_correct=is_correct,
            score=1.0 if is_correct else 0.0,
            feedback=f"Correct! {question.explanation}"
            if is_correct
            else f"Incorrect. The correct answer was '{expected_answer}'. {question.explanation}",
            eval_method="deterministic",
        )

    async def _evaluate_short_answer(
        self,
        question: Question,
        user_answer: str,
        expected_answer: str,
    ) -> EvaluationResult:
        """Grade short answer responses: deterministic exact match first, LLM semantic grading fallback."""
        # 1. Fast deterministic check (case-insensitive and punctuation-stripped)
        u_norm = user_answer.lower().strip("().,;:\"'")
        e_norm = expected_answer.lower().strip("().,;:\"'")

        if u_norm == e_norm:
            return EvaluationResult(
                is_correct=True,
                score=1.0,
                feedback=f"Correct! {question.explanation}",
                eval_method="deterministic",
            )

        # 2. LLM semantic equivalence fallback
        prompt = (
            f"Question Prompt: {question.prompt}\n"
            f"Expected Answer: {question.answer}\n"
            f"Learner Answer: {user_answer}\n"
            f"Explanation Key: {question.explanation}\n\n"
            f"Evaluate if the learner's answer is conceptually correct."
        )

        try:
            llm_result = await self.llm_client.generate_structured(
                prompt=prompt,
                response_model=ShortAnswerEvaluationSchema,
                system_prompt=SHORT_ANSWER_EVAL_SYSTEM_PROMPT,
            )

            is_correct = llm_result.is_correct
            feedback = llm_result.explanation or question.explanation
            if not is_correct and f"'{expected_answer}'" not in feedback:
                feedback = f"Expected '{expected_answer}'. {feedback}"

            return EvaluationResult(
                is_correct=is_correct,
                score=1.0 if is_correct else 0.0,
                feedback=feedback,
                eval_method="llm",
            )
        except Exception as exc:
            logger.error(
                f"LLM short-answer evaluation failed: {exc}. Falling back to deterministic comparison."
            )
            is_correct = u_norm in e_norm or e_norm in u_norm
            return EvaluationResult(
                is_correct=is_correct,
                score=1.0 if is_correct else 0.0,
                feedback=f"{question.explanation}"
                if is_correct
                else f"Expected: {expected_answer}. {question.explanation}",
                eval_method="fallback_deterministic",
            )
