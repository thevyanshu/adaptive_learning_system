"""Unit tests for QuestionSelector adaptive targeting and deduplication."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.models import Question
from app.assessment.repository import QuestionRepository
from app.assessment.selector import QuestionSelector
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository


@pytest.mark.asyncio
async def test_question_selector_difficulty_targeting(db_session: AsyncSession):
    """Test QuestionSelector picks question closest to target difficulty."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    q_repo = QuestionRepository(db_session)
    selector = QuestionSelector(db_session)

    course = await course_repo.create(Course(name="C", slug="c"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="T", slug="t"))
    concept = await concept_repo.create(Concept(topic_id=topic.id, name="Con", slug="con"))

    # Create questions with varied difficulties: 0.2, 0.5, 0.8
    q_easy = await q_repo.create(
        Question(
            prompt="Easy",
            type="mcq",
            difficulty=0.2,
            answer="A",
            options=["A", "B"],
            explanation="E",
        ),
        [concept.id],
    )
    await q_repo.create(
        Question(
            prompt="Med",
            type="mcq",
            difficulty=0.5,
            answer="A",
            options=["A", "B"],
            explanation="M",
        ),
        [concept.id],
    )
    q_hard = await q_repo.create(
        Question(
            prompt="Hard",
            type="mcq",
            difficulty=0.8,
            answer="A",
            options=["A", "B"],
            explanation="H",
        ),
        [concept.id],
    )
    await db_session.commit()

    # User with novice mastery (0.1) -> selects easy
    chosen_novice = await selector.select_question_for_concept(
        "user1", concept.id, target_mastery=0.1
    )
    assert chosen_novice is not None
    assert chosen_novice.id == q_easy.id

    # User with advanced mastery (0.8) -> selects hard
    chosen_advanced = await selector.select_question_for_concept(
        "user1", concept.id, target_mastery=0.8
    )
    assert chosen_advanced is not None
    assert chosen_advanced.id == q_hard.id


@pytest.mark.asyncio
async def test_question_selector_session_distribution(db_session: AsyncSession):
    """Test selecting a batch of questions for a course session."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    q_repo = QuestionRepository(db_session)
    selector = QuestionSelector(db_session)

    course = await course_repo.create(Course(name="Course S", slug="course-s"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="Topic S", slug="topic-s"))
    c1 = await concept_repo.create(Concept(topic_id=topic.id, name="C1", slug="c1"))
    c2 = await concept_repo.create(Concept(topic_id=topic.id, name="C2", slug="c2"))

    await q_repo.create(
        Question(
            prompt="Q1",
            type="mcq",
            difficulty=0.3,
            answer="A",
            options=["A", "B"],
            explanation="E1",
        ),
        [c1.id],
    )
    await q_repo.create(
        Question(
            prompt="Q2",
            type="mcq",
            difficulty=0.6,
            answer="A",
            options=["A", "B"],
            explanation="E2",
        ),
        [c1.id],
    )
    await q_repo.create(
        Question(
            prompt="Q3",
            type="mcq",
            difficulty=0.4,
            answer="A",
            options=["A", "B"],
            explanation="E3",
        ),
        [c2.id],
    )
    await q_repo.create(
        Question(
            prompt="Q4",
            type="mcq",
            difficulty=0.7,
            answer="A",
            options=["A", "B"],
            explanation="E4",
        ),
        [c2.id],
    )
    await db_session.commit()

    questions = await selector.select_questions_for_session(
        user_id="user_session",
        course_id=course.id,
        question_count=3,
    )

    assert len(questions) == 3
    # Distinct questions
    q_ids = [q.id for q in questions]
    assert len(set(q_ids)) == 3
