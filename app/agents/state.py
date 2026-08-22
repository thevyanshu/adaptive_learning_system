"""LangGraph state schema for adaptive learning workflow."""

from typing import TypedDict


class LearningWorkflowState(TypedDict, total=False):
    """Unified state dictionary passed through LangGraph workflow nodes."""

    # Session & User Identifiers
    user_id: str
    course_id: str
    assessment_attempt_id: str | None

    # Current Concept Context
    current_concept_id: str | None
    current_concept_name: str | None
    current_concept_slug: str | None
    current_concept_description: str | None
    current_topic_name: str | None
    concept_difficulty: float

    # Learner Progress Maps
    concept_mastery_map: dict[str, float]
    concept_status_map: dict[str, str]
    selection_reason: str | None
    recommendation_reasons: list[str]
    recommendation_score: float

    # Pedagogical Lesson Output
    lesson_title: str | None
    lesson_overview: str | None
    lesson_code_example: str | None
    lesson_analogy: str | None
    lesson_misconceptions: str | None
    lesson_key_takeaway: str | None
    lesson_full_markdown: str | None

    # Assessment Question Context
    question_id: str | None
    question_prompt: str | None
    question_type: str | None
    question_options: list[str]
    question_difficulty: float

    # Learner Answer & Grading
    learner_answer: str | None
    response_time_ms: float
    is_correct: bool | None
    eval_score: float | None
    eval_feedback: str | None
    eval_method: str | None

    # Mastery & Audit Updates
    mastery_before: float | None
    new_mastery: float | None
    delta_mastery: float | None
    new_status: str | None

    # Workflow Loop & Termination Controls
    step_count: int
    max_steps: int
    is_finished: bool
    finish_reason: str | None
    logs: list[str]
