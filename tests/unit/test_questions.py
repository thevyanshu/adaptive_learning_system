"""Unit tests for Question schema validation and QuestionRepository queries."""

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.models import Question
from app.assessment.repository import QuestionRepository
from app.assessment.schemas import QuestionCreateSchema, QuestionType
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository


def test_question_schema_mcq_validation():
    """Verify MCQ schema requires answer to be in options list."""
    # Valid MCQ
    valid = QuestionCreateSchema(
        prompt="What is 2 + 2 in Python?",
        type=QuestionType.MCQ,
        difficulty=0.1,
        answer="4",
        options=["3", "4", "5"],
        explanation="2 + 2 equals 4.",
        concept_ids=["c1"],
    )
    assert valid.answer == "4"

    # Invalid MCQ: answer not in options
    with pytest.raises(ValidationError):
        QuestionCreateSchema(
            prompt="What is 2 + 2 in Python?",
            type=QuestionType.MCQ,
            difficulty=0.1,
            answer="42",
            options=["3", "4", "5"],
            explanation="2 + 2 equals 4.",
            concept_ids=["c1"],
        )


def test_question_schema_true_false_auto_options():
    """Verify True/False automatically sets options if empty."""
    tf_q = QuestionCreateSchema(
        prompt="Python is dynamically typed.",
        type=QuestionType.TRUE_FALSE,
        difficulty=0.2,
        answer="True",
        options=[],
        explanation="Python resolves types dynamically at runtime.",
        concept_ids=["c1"],
    )
    assert tf_q.options == ["True", "False"]


@pytest.mark.asyncio
async def test_question_repository_filtering(db_session: AsyncSession):
    """Test QuestionRepository creation, concept linkage, and difficulty filtering."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    q_repo = QuestionRepository(db_session)

    course = await course_repo.create(Course(name="Test Course", slug="test-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Test Topic", slug="test-topic")
    )
    concept = await concept_repo.create(
        Concept(topic_id=topic.id, name="Test Concept", slug="test-concept")
    )
    await db_session.commit()

    # Create 3 questions with different difficulties
    q1 = Question(
        prompt="Easy Q",
        type="mcq",
        difficulty=0.2,
        answer="A",
        options=["A", "B"],
        explanation="Easy exp",
    )
    q2 = Question(
        prompt="Medium Q",
        type="true_false",
        difficulty=0.5,
        answer="True",
        options=["True", "False"],
        explanation="Medium exp",
    )
    q3 = Question(
        prompt="Hard Q",
        type="short_answer",
        difficulty=0.9,
        answer="hard_ans",
        options=[],
        explanation="Hard exp",
    )

    await q_repo.create(q1, [concept.id])
    await q_repo.create(q2, [concept.id])
    await q_repo.create(q3, [concept.id])
    await db_session.commit()

    # Query all for concept
    all_qs = await q_repo.list_by_concept(concept.id)
    assert len(all_qs) == 3

    # Query easy questions
    easy_qs = await q_repo.list_by_concept(concept.id, min_difficulty=0.0, max_difficulty=0.3)
    assert len(easy_qs) == 1
    assert easy_qs[0].prompt == "Easy Q"

    # Query hard questions
    hard_qs = await q_repo.list_by_concept(concept.id, min_difficulty=0.7, max_difficulty=1.0)
    assert len(hard_qs) == 1
    assert hard_qs[0].prompt == "Hard Q"

    # Verify counts
    count = await q_repo.count_for_concept(concept.id)
    assert count == 3
