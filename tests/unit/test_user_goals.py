"""Unit tests for user learning goals and deadline-aware priority scoring (V2.5)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.goals import GoalService, UserGoalCreateSchema
from app.learner.models import User
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_user_goal_creation_and_urgency_boost(db_session: AsyncSession):
    """Test creating user goals and verifying deadline-aware urgency boost in recommendations."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)

    course = await course_repo.create(Course(name="Goal Course", slug="goal-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Goal Topic", slug="goal-topic")
    )
    c_recursion = await concept_repo.create(
        Concept(topic_id=topic.id, name="Recursion", slug="recursion-goal")
    )
    c_loops = await concept_repo.create(Concept(topic_id=topic.id, name="Loops", slug="loops-goal"))
    user = await user_repo.create(User(username="goal_learner", display_name="Goal Learner"))
    await db_session.commit()

    goal_service = GoalService(db_session)

    # Add goal targeting Recursion within 2 days
    target_date = datetime.now(UTC) + timedelta(days=2)
    goal = await goal_service.create_goal(
        UserGoalCreateSchema(
            user_id=user.id,
            target_skill="Recursion",
            course_id=course.id,
            target_date=target_date,
            priority="URGENT",
        )
    )
    await db_session.commit()

    # Recommender should boost Recursion
    recommender = ConceptRecommender(db_session)
    recs = await recommender.recommend_concepts(user.id, course.id)
    rec_by_slug = {r.concept: r for r in recs}

    assert any("aligned_with_goal: Recursion" in r for r in rec_by_slug["recursion-goal"].reasons)
    assert rec_by_slug["recursion-goal"].score > rec_by_slug["loops-goal"].score
