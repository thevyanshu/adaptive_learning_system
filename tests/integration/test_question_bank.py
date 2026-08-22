"""Integration tests for question bank ingestion, concept mapping, and filtering."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.repository import QuestionRepository
from app.assessment.service import QuestionService
from app.curriculum.repository import ConceptRepository
from app.curriculum.service import CurriculumService


@pytest.mark.asyncio
async def test_ingest_and_query_seed_question_bank(db_session: AsyncSession):
    """Test full cycle of ingesting Python course followed by 36 seed questions."""
    curr_service = CurriculumService(db_session)
    q_service = QuestionService(db_session)
    q_repo = QuestionRepository(db_session)
    concept_repo = ConceptRepository(db_session)

    # 1. Ingest Python Course
    course_path = Path("data") / "courses" / "python.yaml"
    course = await curr_service.ingest_course_from_file(course_path)
    assert course is not None

    # 2. Ingest Seed Questions
    questions_path = Path("data") / "questions" / "python_questions.yaml"
    ingested_questions = await q_service.ingest_questions_from_file(questions_path)

    # 3. Assert count and database persistence
    assert len(ingested_questions) == 36
    total_in_db = await q_repo.count_all()
    assert total_in_db == 36

    # 4. Verify every concept in the course has associated questions
    all_concepts = await concept_repo.list_by_course(course.id)
    assert len(all_concepts) == 12

    for concept in all_concepts:
        concept_questions = await q_repo.list_by_concept(concept.id)
        assert len(concept_questions) >= 2, f"Concept '{concept.slug}' has fewer than 2 questions"

    # 5. Verify difficulty filtering for 'variables' concept
    variables_concept = next(c for c in all_concepts if c.slug == "variables")
    easy_vars = await q_service.get_questions_for_concept(
        concept_id=variables_concept.id,
        min_difficulty=0.0,
        max_difficulty=0.3,
    )
    assert len(easy_vars) >= 1

    # 6. Verify single question lookup with schema serialization
    sample_q = ingested_questions[0]
    fetched_schema = await q_service.get_question_by_id(sample_q.id)
    assert fetched_schema is not None
    assert fetched_schema.prompt == sample_q.prompt
    assert len(fetched_schema.concept_ids) >= 1
