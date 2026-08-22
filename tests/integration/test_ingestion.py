"""Integration tests for course YAML ingestion and database persistence."""

from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.graph import DependencyCycleError
from app.curriculum.models import Concept, ConceptDependency, Course
from app.curriculum.service import CurriculumService


@pytest.mark.asyncio
async def test_ingest_python_course(db_session: AsyncSession):
    """Test full ingestion of python.yaml into the database."""
    service = CurriculumService(db_session)
    course_path = Path("data") / "courses" / "python.yaml"

    course = await service.ingest_course_from_file(course_path)

    assert course is not None
    assert course.name == "Python Fundamentals"
    assert course.slug == "python-fundamentals"
    assert len(course.topics) == 5

    # Check total concepts in database
    concepts_stmt = (
        select(Concept).join(Concept.topic).where(Concept.topic.has(course_id=course.id))
    )
    result = await db_session.execute(concepts_stmt)
    concepts = result.scalars().all()
    assert len(concepts) == 12

    # Verify specific concept details and prerequisite relationships
    concept_map = {c.slug: c for c in concepts}
    assert "variables" in concept_map
    assert "classes" in concept_map
    assert "inheritance" in concept_map
    assert "polymorphism" in concept_map

    # Check that inheritance has prerequisites 'classes' and 'objects'
    inheritance = concept_map["inheritance"]
    prereq_slugs = {prereq.slug for prereq in inheritance.direct_prerequisites}
    assert "classes" in prereq_slugs
    assert "objects" in prereq_slugs

    # Check dependencies count
    deps_stmt = select(ConceptDependency)
    deps_result = await db_session.execute(deps_stmt)
    dependencies = deps_result.scalars().all()
    assert len(dependencies) >= 10


@pytest.mark.asyncio
async def test_idempotent_reingestion(db_session: AsyncSession):
    """Test that running ingestion twice does not create duplicates or fail."""
    service = CurriculumService(db_session)
    course_path = Path("data") / "courses" / "python.yaml"

    # Ingest once
    course1 = await service.ingest_course_from_file(course_path)
    # Ingest twice
    course2 = await service.ingest_course_from_file(course_path)

    assert course1.slug == course2.slug

    # Total courses should still be 1
    courses_stmt = select(Course).where(Course.slug == "python-fundamentals")
    result = await db_session.execute(courses_stmt)
    courses = result.scalars().all()
    assert len(courses) == 1


@pytest.mark.asyncio
async def test_ingest_cyclic_course_fails(db_session: AsyncSession):
    """Test that an invalid course with circular dependencies is rejected."""
    service = CurriculumService(db_session)
    cyclic_yaml = """
name: "Cyclic Course"
slug: "cyclic-course"
description: "Invalid course with cycle"
topics:
  - name: "Topic 1"
    slug: "topic-1"
    concepts:
      - name: "Concept A"
        slug: "concept-a"
        difficulty: 0.2
        prerequisites: ["concept-b"]
      - name: "Concept B"
        slug: "concept-b"
        difficulty: 0.3
        prerequisites: ["concept-a"]
"""
    with pytest.raises(DependencyCycleError):
        await service.ingest_course_from_yaml(cyclic_yaml)
