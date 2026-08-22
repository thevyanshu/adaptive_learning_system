"""Unit tests for cross-course knowledge graph transfer (V2.6)."""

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
from app.learner.models import User, UserConceptState
from app.learner.repository import UserConceptStateRepository, UserRepository


@pytest.mark.asyncio
async def test_cross_course_prerequisite_transfer(db_session: AsyncSession):
    """Test that mastery acquired in Course A satisfies prerequisite in Course B."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    dep_repo = ConceptDependencyRepository(db_session)
    user_repo = UserRepository(db_session)
    state_repo = UserConceptStateRepository(db_session)

    # Course 1: Python Fundamentals
    c1 = await course_repo.create(Course(name="Python Fundamentals", slug="py-fund"))
    t1 = await topic_repo.create(Topic(course_id=c1.id, name="Basics", slug="py-basics"))
    concept_variables = await concept_repo.create(
        Concept(topic_id=t1.id, name="Variables", slug="py-vars")
    )

    # Course 2: Advanced Data Structures
    c2 = await course_repo.create(Course(name="Advanced Data Structures", slug="adv-ds"))
    t2 = await topic_repo.create(Topic(course_id=c2.id, name="Trees", slug="trees-topic"))
    concept_bst = await concept_repo.create(
        Concept(topic_id=t2.id, name="Binary Search Tree", slug="bst")
    )

    # BST in Course 2 depends on Variables in Course 1
    await dep_repo.create(
        ConceptDependency(concept_id=concept_bst.id, prerequisite_id=concept_variables.id)
    )

    user = await user_repo.create(User(username="cross_learner", display_name="Cross Learner"))
    await db_session.commit()

    recommender = ConceptRecommender(db_session)

    # 1. Before mastering Variables, BST is BLOCKED
    recs_initial = await recommender.recommend_concepts(user.id, c2.id)
    bst_rec = next(r for r in recs_initial if r.concept == "bst")
    assert bst_rec.is_blocked is True
    assert bst_rec.priority_level == "BLOCKED"

    # 2. Learner masters Variables in Course 1
    await state_repo.create(
        UserConceptState(
            user_id=user.id,
            concept_id=concept_variables.id,
            mastery=0.90,
            status="mastered",
        )
    )
    await db_session.commit()

    # 3. BST in Course 2 is now UNBLOCKED and recommended with high priority
    recs_after = await recommender.recommend_concepts(user.id, c2.id)
    bst_after = next(r for r in recs_after if r.concept == "bst")
    assert bst_after.is_blocked is False
    assert bst_after.priority_level in ("HIGH", "URGENT", "MEDIUM")
    assert any("prerequisite importance=high (all satisfied)" in r for r in bst_after.reasons)
