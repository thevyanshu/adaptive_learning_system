"""Code execution and evaluation API router."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.assessment.code_evaluator import CodeEvaluator, CodeExecutionResult

router = APIRouter(prefix="/code", tags=["Code Evaluation"])


class CodeEvaluationRequestSchema(BaseModel):
    student_code: str
    test_assertions: str
    timeout_seconds: float = 3.0


@router.post("/evaluate", response_model=CodeExecutionResult)
async def evaluate_code(
    data: CodeEvaluationRequestSchema,
) -> CodeExecutionResult:
    """Safely execute Python code against test assertions in an isolated sandbox."""
    evaluator = CodeEvaluator()
    return await evaluator.evaluate_submission(
        student_code=data.student_code,
        test_assertions=data.test_assertions,
        timeout_seconds=data.timeout_seconds,
    )
