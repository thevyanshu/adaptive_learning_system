"""Unit tests for prerequisite safety and blocked progression (V1.4)."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, ConceptDependency, Course, Topic
from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import (
    ConceptDependencyRepository,
    ConceptRepository,
    CourseRepository,
    TopicRepository,
)
from app.learner.models import User
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_prerequisite_safety_blocks_advanced_concept(db_session: AsyncSession):
    """Test that concepts whose prerequisites are weak (< 0.50) are marked as BLOCKED."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    dep_repo = ConceptDependencyRepository(db_session)
    user_repo = UserRepository(db_session)
    recommender = ConceptRecommender(db_session)

    course = await course_repo.create(Course(name="Safety Course", slug="safety-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Safety Topic", slug="safety-topic")
    )
    c1 = await concept_repo.create(
        Concept(topic_id=topic.id, name="Prereq Concept", slug="prereq-con")
    )
    c2 = await concept_repo.create(
        Concept(topic_id=topic.id, name="Advanced Concept", slug="adv-con")
    )
    await dep_repo.create(ConceptDependency(concept_id=c2.id, prerequisite_id=c1.id))
    user = await user_repo.create(User(username="safety_user", display_name="Safety User"))
    await db_session.commit()

    # User has mastery=0.0 on c1 -> c2 must be BLOCKED
    recs = await recommender.recommend_concepts(user.id, course.id)
    rec_by_slug = {r.concept: r for r in recs}

    assert rec_by_slug["prereq-con"].priority_level in ("HIGH", "URGENT")
    assert rec_by_slug["adv-con"].priority_level == "BLOCKED"
    assert rec_by_slug["adv-con"].is_blocked is True
    assert any("blocked_by_prerequisite" in r for r in rec_by_slug["adv-con"].reasons)
