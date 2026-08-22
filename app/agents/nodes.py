"""LangGraph nodes executing the adaptive learning lifecycle."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.state import LearningWorkflowState
from app.assessment.evaluator import AssessmentEvaluator
from app.assessment.models import Question
from app.assessment.repository import QuestionRepository
from app.assessment.selector import QuestionSelector
from app.content.service import ContentService
from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import ConceptRepository
from app.learner.service import LearnerService

logger = logging.getLogger(__name__)


async def load_learner_state_node(
    state: LearningWorkflowState,
    session: AsyncSession,
) -> dict:
    """Load learner's current course progress and concept knowledge states from database."""
    learner_service = LearnerService(session)
    user_id = state["user_id"]
    course_id = state["course_id"]

    progress = await learner_service.get_learner_course_progress(
        user_id=user_id, course_id=course_id
    )

    mastery_map: dict[str, float] = {}
    status_map: dict[str, str] = {}

    for cs in progress.concept_states:
        mastery_map[cs.concept_id] = cs.mastery
        status_map[cs.concept_id] = cs.status

    logs = list(state.get("logs", []))
    logs.append(
        f"Loaded progress for user {user_id}: {progress.mastered_concepts}/{progress.total_concepts} mastered."
    )

    return {
        "concept_mastery_map": mastery_map,
        "concept_status_map": status_map,
        "step_count": state.get("step_count", 0),
        "max_steps": state.get("max_steps", 10),
        "is_finished": False,
        "logs": logs,
    }


async def select_concept_node(
    state: LearningWorkflowState,
    session: AsyncSession,
) -> dict:
    """Deterministically select the next concept using ConceptRecommender multi-factor ranking."""
    if state.get("is_finished"):
        return {}

    user_id = state["user_id"]
    course_id = state["course_id"]
    step_count = state.get("step_count", 0)
    max_steps = state.get("max_steps", 10)

    if step_count >= max_steps:
        return {
            "is_finished": True,
            "finish_reason": f"Target step limit of {max_steps} reached for this learning session.",
        }

    recommender = ConceptRecommender(session)
    recommendations = await recommender.recommend_concepts(
        user_id=user_id,
        course_id=course_id,
        limit=5,
    )

    if not recommendations:
        return {
            "is_finished": True,
            "finish_reason": "All concepts in this course are mastered! Course completed successfully!",
        }

    # Pick highest ranked recommendation
    top_rec = recommendations[0]

    concept_repo = ConceptRepository(session)
    chosen_concept = await concept_repo.get_by_id(top_rec.concept_id)

    if not chosen_concept:
        raise ValueError(f"Recommended concept '{top_rec.concept_id}' not found")

    reason = top_rec.summary

    logs = list(state.get("logs", []))
    logs.append(
        f"Concept Selected: '{chosen_concept.name}' ({chosen_concept.slug}) [Priority: {top_rec.priority_level}] - {reason}"
    )

    return {
        "current_concept_id": chosen_concept.id,
        "current_concept_name": chosen_concept.name,
        "current_concept_slug": chosen_concept.slug,
        "current_concept_description": chosen_concept.description,
        "concept_difficulty": chosen_concept.difficulty,
        "selection_reason": reason,
        "recommendation_reasons": top_rec.reasons,
        "recommendation_score": top_rec.score,
        "logs": logs,
    }


async def teach_node(
    state: LearningWorkflowState,
    session: AsyncSession,
    content_service: ContentService | None = None,
) -> dict:
    """Generate structured educational lesson and record concept view."""
    if state.get("is_finished") or not state.get("current_concept_id"):
        return {}

    user_id = state["user_id"]
    concept_id = state["current_concept_id"]
    concept_name = state.get("current_concept_name", "Concept")
    concept_description = state.get("current_concept_description", "")
    current_mastery = state.get("concept_mastery_map", {}).get(concept_id, 0.0)

    cs = content_service or ContentService()
    lesson = await cs.generate_lesson(
        concept_name=concept_name,
        concept_description=concept_description,
        learner_mastery=current_mastery,
    )

    # Record lesson view in database
    learner_service = LearnerService(session)
    await learner_service.record_lesson_view(user_id=user_id, concept_id=concept_id)

    logs = list(state.get("logs", []))
    logs.append(f"Generated and delivered lesson for '{concept_name}'.")

    return {
        "lesson_title": lesson.title,
        "lesson_overview": lesson.overview,
        "lesson_code_example": lesson.code_example,
        "lesson_analogy": lesson.analogy,
        "lesson_misconceptions": lesson.common_misconceptions,
        "lesson_key_takeaway": lesson.key_takeaway,
        "lesson_full_markdown": lesson.to_markdown(),
        "logs": logs,
    }


async def assess_node(
    state: LearningWorkflowState,
    session: AsyncSession,
    selector: QuestionSelector | None = None,
) -> dict:
    """Select a targeted assessment question for the active concept."""
    if state.get("is_finished") or not state.get("current_concept_id"):
        return {}

    user_id = state["user_id"]
    concept_id = state["current_concept_id"]
    target_mastery = state.get("concept_mastery_map", {}).get(concept_id, 0.0)

    qs = selector or QuestionSelector(session)
    question = await qs.select_question_for_concept(
        user_id=user_id,
        concept_id=concept_id,
        target_mastery=target_mastery,
    )

    if not question:
        # Fallback generic question if none in bank
        return {
            "question_id": "fallback-q",
            "question_prompt": f"Explain how {state.get('current_concept_name')} works in Python.",
            "question_type": "short_answer",
            "question_options": [],
            "question_difficulty": 0.5,
        }

    logs = list(state.get("logs", []))
    logs.append(f"Selected question: '{question.prompt[:40]}...' (diff={question.difficulty:.2f})")

    return {
        "question_id": question.id,
        "question_prompt": question.prompt,
        "question_type": question.type,
        "question_options": question.options or [],
        "question_difficulty": question.difficulty,
        "logs": logs,
    }


async def evaluate_and_update_node(
    state: LearningWorkflowState,
    session: AsyncSession,
    evaluator: AssessmentEvaluator | None = None,
) -> dict:
    """Grade submitted answer, update concept mastery via EMA, and log audit event."""
    if state.get("is_finished") or not state.get("question_id"):
        return {}

    user_id = state["user_id"]
    concept_id = state["current_concept_id"]
    question_id = state["question_id"]
    learner_answer = state.get("learner_answer", "")
    response_time_ms = state.get("response_time_ms", 0.0)

    q_repo = QuestionRepository(session)
    question = await q_repo.get_by_id(question_id)

    if not question:
        # Create a temporary question instance if fallback
        question = Question(
            prompt=state.get("question_prompt", ""),
            type=state.get("question_type", "short_answer"),
            difficulty=state.get("question_difficulty", 0.5),
            answer="valid",
            options=[],
            explanation="Standard verification.",
        )

    ev = evaluator or AssessmentEvaluator()
    eval_result = await ev.evaluate_answer(question, learner_answer)

    # Deterministically update learner mastery in database
    learner_service = LearnerService(session)
    updated_state, mastery_result = await learner_service.record_evidence(
        user_id=user_id,
        concept_id=concept_id,
        is_correct=eval_result.is_correct,
        difficulty=question.difficulty,
        question_id=question_id,
        response_time_ms=response_time_ms,
    )

    # Update state maps
    mastery_map = dict(state.get("concept_mastery_map", {}))
    status_map = dict(state.get("concept_status_map", {}))
    mastery_map[concept_id] = mastery_result.new_mastery
    status_map[concept_id] = mastery_result.new_status

    step_count = state.get("step_count", 0) + 1

    logs = list(state.get("logs", []))
    logs.append(
        f"Answer Graded ({'Correct' if eval_result.is_correct else 'Incorrect'}): "
        f"Mastery {mastery_result.previous_mastery:.2f} -> {mastery_result.new_mastery:.2f} "
        f"({mastery_result.delta_mastery:+.2f})"
    )

    return {
        "is_correct": eval_result.is_correct,
        "eval_score": eval_result.score,
        "eval_feedback": eval_result.feedback,
        "eval_method": eval_result.eval_method,
        "mastery_before": mastery_result.previous_mastery,
        "new_mastery": mastery_result.new_mastery,
        "delta_mastery": mastery_result.delta_mastery,
        "new_status": mastery_result.new_status,
        "concept_mastery_map": mastery_map,
        "concept_status_map": status_map,
        "step_count": step_count,
        "logs": logs,
    }
