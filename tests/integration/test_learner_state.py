"""Integration tests for end-to-end learner state management, progress calculation, and mastery progression."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.service import CurriculumService
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_learner_course_lifecycle_and_mastery_progression(db_session: AsyncSession):
    """Test full cycle: course ingestion -> new user -> neutral states -> lesson view -> assessment updates."""
    curr_service = CurriculumService(db_session)
    learner_service = LearnerService(db_session)

    # 1. Ingest Python course
    course_path = Path("data") / "courses" / "python.yaml"
    course = await curr_service.ingest_course_from_file(course_path)

    # 2. Register new learner
    user = await learner_service.get_or_create_user(
        username="learner_bob",
        display_name="Bob Learner",
    )

    # 3. Check initial course progress: all 12 concepts unlearned
    progress = await learner_service.get_learner_course_progress(user.id, course.id)
    assert progress.total_concepts == 12
    assert progress.unlearned_concepts == 12
    assert progress.mastered_concepts == 0
    assert progress.average_mastery == 0.0

    # Locate 'variables' concept
    variables_concept = next(c for c in course.topics[0].concepts if c.slug == "variables")

    # 4. Record lesson view for 'variables'
    state_after_lesson = await learner_service.record_lesson_view(user.id, variables_concept.id)
    assert state_after_lesson.status == "learning"
    assert state_after_lesson.mastery == 0.20

    # 5. Record first correct assessment answer on 'variables'
    state1, result1 = await learner_service.record_evidence(
        user_id=user.id,
        concept_id=variables_concept.id,
        is_correct=True,
        difficulty=0.2,
    )
    # new_mastery = 0.7 * 0.20 + 0.3 * (0.7 + 0.2*0.3) = 0.14 + 0.228 = 0.368
    assert state1.attempt_count == 1
    assert state1.correct_count == 1
    assert state1.mastery > 0.30

    # 6. Record second correct assessment answer on 'variables'
    state2, result2 = await learner_service.record_evidence(
        user_id=user.id,
        concept_id=variables_concept.id,
        is_correct=True,
        difficulty=0.3,
    )
    assert state2.attempt_count == 2
    assert state2.correct_count == 2
    assert result2.new_mastery > result1.new_mastery

    # 7. Record successive correct answers to achieve mastery (mastery >= 0.80 and attempt >= 2)
    await learner_service.record_evidence(
        user.id, variables_concept.id, is_correct=True, difficulty=0.8
    )
    await learner_service.record_evidence(
        user.id, variables_concept.id, is_correct=True, difficulty=0.8
    )
    await learner_service.record_evidence(
        user.id, variables_concept.id, is_correct=True, difficulty=0.9
    )
    await learner_service.record_evidence(
        user.id, variables_concept.id, is_correct=True, difficulty=0.9
    )

    final_state = await learner_service.get_concept_state(user.id, variables_concept.id)
    assert final_state.mastery >= 0.80
    assert final_state.status == "mastered"

    # 8. Re-evaluate progress across entire course
    updated_progress = await learner_service.get_learner_course_progress(user.id, course.id)
    assert updated_progress.mastered_concepts == 1
    assert updated_progress.unlearned_concepts == 11
    assert updated_progress.average_mastery > 0.06
