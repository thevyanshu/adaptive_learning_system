"""Unit tests for curriculum models, graph algorithms, cycle detection, and repositories."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.graph import (
    DependencyCycleError,
    MissingConceptError,
    get_transitive_dependents,
    get_transitive_prerequisites,
    validate_dag,
)
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import (
    ConceptDependencyRepository,
    ConceptRepository,
    CourseRepository,
    TopicRepository,
)
from app.curriculum.schemas import ConceptIngestSchema

# --- Graph & DAG Validation Tests ---


def test_dag_valid_linear_dependency():
    """Test DAG validation with valid linear chain."""
    concepts = ["variables", "data-types", "functions"]
    dependencies = [("data-types", "variables"), ("functions", "data-types")]

    order = validate_dag(concepts, dependencies)
    assert order == ["variables", "data-types", "functions"]


def test_dag_branching_and_merging():
    """Test DAG with branching and multiple prerequisites."""
    concepts = ["a", "b", "c", "d"]
    # d depends on b and c; b and c depend on a
    dependencies = [("b", "a"), ("c", "a"), ("d", "b"), ("d", "c")]

    order = validate_dag(concepts, dependencies)
    assert order[0] == "a"
    assert order[-1] == "d"
    assert set(order[1:3]) == {"b", "c"}


def test_dag_direct_cycle_detection():
    """Test that a direct cycle (A -> B -> A) raises DependencyCycleError."""
    concepts = ["a", "b"]
    dependencies = [("b", "a"), ("a", "b")]

    with pytest.raises(DependencyCycleError) as exc_info:
        validate_dag(concepts, dependencies)
    assert "Invalid prerequisite dependency cycle detected" in str(exc_info.value)


def test_dag_multi_node_cycle_detection():
    """Test multi-node cycle (A -> B -> C -> A)."""
    concepts = ["a", "b", "c", "d"]
    dependencies = [("b", "a"), ("c", "b"), ("a", "c")]

    with pytest.raises(DependencyCycleError):
        validate_dag(concepts, dependencies)


def test_dag_self_dependency_detection():
    """Test that self-referencing dependency (A -> A) raises DependencyCycleError."""
    concepts = ["a"]
    dependencies = [("a", "a")]

    with pytest.raises(DependencyCycleError):
        validate_dag(concepts, dependencies)


def test_dag_missing_concept_dependency():
    """Test that referencing a non-existent prerequisite raises MissingConceptError."""
    concepts = ["a", "b"]
    dependencies = [("b", "non_existent")]

    with pytest.raises(MissingConceptError) as exc_info:
        validate_dag(concepts, dependencies)
    assert "non_existent" in str(exc_info.value)


def test_transitive_prerequisites():
    """Test transitive prerequisite calculation."""
    dep_map = {
        "c": {"b"},
        "b": {"a"},
        "a": set(),
        "d": {"c"},
    }
    prereqs_of_d = get_transitive_prerequisites("d", dep_map)
    assert prereqs_of_d == {"a", "b", "c"}


def test_transitive_dependents():
    """Test transitive dependent calculation."""
    dependents_map = {
        "a": {"b", "c"},
        "b": {"d"},
        "c": {"d"},
        "d": set(),
    }
    dependents_of_a = get_transitive_dependents("a", dependents_map)
    assert dependents_of_a == {"b", "c", "d"}


# --- Schema Normalization Tests ---


def test_concept_schema_difficulty_normalization():
    """Test difficulty normalization from 1-5 scale and 0.0-1.0 scale."""
    c1 = ConceptIngestSchema(name="Easy", slug="easy", difficulty=1)
    assert c1.difficulty == 0.0

    c2 = ConceptIngestSchema(name="Medium", slug="med", difficulty=3)
    assert c2.difficulty == 0.5

    c3 = ConceptIngestSchema(name="Hard", slug="hard", difficulty=5)
    assert c3.difficulty == 1.0

    c4 = ConceptIngestSchema(name="Direct Float", slug="df", difficulty=0.42)
    assert c4.difficulty == 0.42


# --- Repository CRUD & Persistence Tests ---


@pytest.mark.asyncio
async def test_curriculum_repository_crud(db_session: AsyncSession):
    """Test creating and querying Course, Topic, Concept, and ConceptDependency."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    dep_repo = ConceptDependencyRepository(db_session)

    # 1. Create Course
    course = Course(name="Python Test", slug="python-test", description="Test Course")
    await course_repo.create(course)
    assert course.id is not None

    # 2. Create Topic
    topic = Topic(course_id=course.id, name="Basics", slug="basics", order_index=0)
    await topic_repo.create(topic)
    assert topic.id is not None

    # 3. Create Concepts
    c1 = Concept(
        topic_id=topic.id,
        name="Variables",
        slug="variables",
        difficulty_estimate=0.2,
        order_index=0,
    )
    c2 = Concept(
        topic_id=topic.id,
        name="Conditionals",
        slug="conditionals",
        difficulty_estimate=0.4,
        order_index=1,
    )
    await concept_repo.create(c1)
    await concept_repo.create(c2)

    # 4. Create Dependency: Conditionals requires Variables
    dep = await dep_repo.add_dependency(concept_id=c2.id, prerequisite_id=c1.id)
    assert dep.id is not None

    await db_session.commit()

    # 5. Verify Hydration
    fetched_course = await course_repo.get_by_slug("python-test")
    assert fetched_course is not None
    assert len(fetched_course.topics) == 1
    assert len(fetched_course.topics[0].concepts) == 2

    # 6. Verify Concept Dependency associations
    fetched_c2 = await concept_repo.get_by_id(c2.id)
    assert fetched_c2 is not None
    assert len(fetched_c2.direct_prerequisites) == 1
    assert fetched_c2.direct_prerequisites[0].slug == "variables"

    fetched_c1 = await concept_repo.get_by_id(c1.id)
    assert fetched_c1 is not None
    assert len(fetched_c1.direct_dependents) == 1
    assert fetched_c1.direct_dependents[0].slug == "conditionals"
