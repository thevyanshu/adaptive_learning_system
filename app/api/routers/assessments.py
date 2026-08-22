"""Assessment and grading API router."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.schemas import (
    AssessmentAttemptResponseSchema,
    QuestionAttemptResponseSchema,
    QuestionResponseSchema,
)
from app.assessment.service import AssessmentService
from app.db.session import get_db_session

router = APIRouter(prefix="/assessments", tags=["Assessments"])


class AssessmentStartRequestSchema(BaseModel):
    user_id: str
    course_id: str
    concept_ids: list[str] | None = None
    question_count: int = Field(default=5, ge=1, le=20)


class AssessmentStartResponseSchema(BaseModel):
    attempt: AssessmentAttemptResponseSchema
    questions: list[QuestionResponseSchema]


class AnswerSubmissionSchema(BaseModel):
    student_response: str
    response_time_ms: float = 0.0


class AnswerSubmissionResultSchema(BaseModel):
    question_attempt: QuestionAttemptResponseSchema
    is_correct: bool
    feedback: str
    delta_mastery: float


def _map_question(q: Any) -> QuestionResponseSchema:
    c_ids = [link.concept_id for link in q.concept_links] if hasattr(q, "concept_links") and q.concept_links else []
    return QuestionResponseSchema(
        id=q.id,
        prompt=q.prompt,
        type=q.type,
        difficulty=q.difficulty,
        answer=q.answer,
        options=q.options or [],
        explanation=q.explanation,
        is_active=q.is_active,
        created_at=q.created_at,
        concept_ids=c_ids,
    )


def _map_attempt(att: Any) -> AssessmentAttemptResponseSchema:
    return AssessmentAttemptResponseSchema(
        id=att.id,
        user_id=att.user_id,
        course_id=att.course_id,
        status=att.status,
        score=att.score,
        total_questions=att.total_questions,
        correct_questions=att.correct_questions,
        started_at=att.started_at,
        completed_at=att.completed_at,
        question_attempts=[],
    )


def _map_question_attempt(qa: Any) -> QuestionAttemptResponseSchema:
    return QuestionAttemptResponseSchema(
        id=qa.id,
        assessment_attempt_id=qa.assessment_attempt_id,
        question_id=qa.question_id,
        concept_id=qa.concept_id,
        user_answer=qa.user_answer,
        is_correct=qa.is_correct,
        score=qa.score,
        difficulty=qa.difficulty,
        response_time_ms=qa.response_time_ms,
        feedback=qa.feedback,
        eval_method=qa.eval_method,
        created_at=qa.created_at,
    )


@router.post(
    "/start", response_model=AssessmentStartResponseSchema, status_code=status.HTTP_201_CREATED
)
async def start_assessment(
    data: AssessmentStartRequestSchema,
    session: AsyncSession = Depends(get_db_session),
) -> AssessmentStartResponseSchema:
    """Initialize a targeted assessment attempt."""
    svc = AssessmentService(session)
    attempt, questions = await svc.start_assessment(
        user_id=data.user_id,
        course_id=data.course_id,
        concept_ids=data.concept_ids,
        question_count=data.question_count,
    )
    return AssessmentStartResponseSchema(
        attempt=_map_attempt(attempt),
        questions=[_map_question(q) for q in questions],
    )


@router.post("/{attempt_id}/answer/{question_id}", response_model=AnswerSubmissionResultSchema)
async def submit_question_answer(
    attempt_id: str,
    question_id: str,
    data: AnswerSubmissionSchema,
    session: AsyncSession = Depends(get_db_session),
) -> AnswerSubmissionResultSchema:
    """Submit learner response for a question, evaluate accuracy, and calibrate mastery."""
    svc = AssessmentService(session)
    try:
        q_attempt, eval_result, mastery_res = await svc.submit_question_answer(
            assessment_attempt_id=attempt_id,
            question_id=question_id,
            user_answer=data.student_response,
            response_time_ms=data.response_time_ms,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return AnswerSubmissionResultSchema(
        question_attempt=_map_question_attempt(q_attempt),
        is_correct=eval_result.is_correct,
        feedback=eval_result.feedback,
        delta_mastery=mastery_res.delta_mastery,
    )
