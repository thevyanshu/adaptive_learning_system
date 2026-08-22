"""Enumerations and definitions for learner events and interaction audit logging."""

from enum import StrEnum


class LearningEventType(StrEnum):
    """Supported types of learning and assessment interaction events."""

    COURSE_STARTED = "course_started"
    TOPIC_STARTED = "topic_started"
    CONCEPT_LEARNED = "concept_learned"
    QUESTION_PRESENTED = "question_presented"
    QUESTION_ANSWERED = "question_answered"
    ANSWER_CORRECT = "answer_correct"
    ANSWER_INCORRECT = "answer_incorrect"
    HINT_REQUESTED = "hint_requested"
    EXPLANATION_REQUESTED = "explanation_requested"
    ASSESSMENT_STARTED = "assessment_started"
    ASSESSMENT_COMPLETED = "assessment_completed"
