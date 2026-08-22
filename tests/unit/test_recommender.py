"""Unit tests for ConceptRecommender explainability and structured reasons."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import (
    ConceptRepository,
    CourseRepository,
    TopicRepository,
)
from app.learner.models import User
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_concept_recommender_structured_reasons(db_session: AsyncSession):
    """Test recommender produces structured reasons matching roadmap specification."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)
    recommender = ConceptRecommender(db_session)
    course = await course_repo.create(Course(name="Rec Course", slug="rec-course"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="Rec Topic", slug="rec-topic"))
    await concept_repo.create(Concept(topic_id=topic.id, name="Variables", slug="variables"))
    await concept_repo.create(Concept(topic_id=topic.id, name="Inheritance", slug="inheritance"))
    user = await user_repo.create(User(username="rec_user", display_name="Rec User"))
    await db_session.commit()

    # Variables has 0 attempts -> mastery=0.00
    recs = await recommender.recommend_concepts(user.id, course.id)
    assert len(recs) == 2

    # Check top recommendation structured reasons
    top = recs[0]
    assert top.concept in ("variables", "inheritance")
    assert any("mastery=" in r for r in top.reasons)
    assert any("prerequisite importance=" in r for r in top.reasons)
    assert any("recent assessment weakness=" in r for r in top.reasons)
    assert top.summary is not None
