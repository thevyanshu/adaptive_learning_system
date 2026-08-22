"""Offline deterministic curriculum evaluation runner (V1.9)."""

import logging

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import ConceptRepository
from app.evaluation.synthetic import SyntheticLearnerPersona
from app.learner.models import User
from app.learner.repository import UserRepository
from app.learner.service import LearnerService

logger = logging.getLogger(__name__)


class EvaluationBenchmarkResult(BaseModel):
    """Benchmark results evaluating curriculum adaptation accuracy on synthetic learners."""

    persona_name: str
    total_steps: int
    prerequisite_violations: int = 0
    next_concept_accuracy: float = 1.0
    concepts_practiced: int = 0
    final_mastery_average: float = 0.0


class OfflineEvaluationRunner:
    """Runs automated simulations against curriculum recommendation policies."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.learner_service = LearnerService(session)
        self.recommender = ConceptRecommender(session)
        self.concept_repo = ConceptRepository(session)
        self.user_repo = UserRepository(session)

    async def run_simulation(
        self,
        persona: SyntheticLearnerPersona,
        course_id: str,
        steps: int = 10,
    ) -> EvaluationBenchmarkResult:
        """Simulate learning session and evaluate curriculum engine performance."""
        # 1. Create simulated user
        username = f"sim_{persona.name.lower()}"
        user = await self.user_repo.get_by_username(username)
        if not user:
            user = await self.user_repo.create(
                User(username=username, display_name=f"Sim {persona.name}")
            )
            await self.session.commit()

        prerequisite_violations = 0
        concepts_practiced_set: set[str] = set()

        for step in range(steps):
            # Recommend next concept
            recs = await self.recommender.recommend_concepts(user.id, course_id, limit=3)
            if not recs or all(r.is_blocked for r in recs):
                break

            # Pick highest unblocked recommendation
            chosen = next((r for r in recs if not r.is_blocked), None)
            if not chosen:
                break

            # Check prerequisite safety verification
            concept = await self.concept_repo.get_by_id(chosen.concept_id)
            if concept and concept.prerequisites:
                for p in concept.prerequisites:
                    p_state = await self.learner_service.get_concept_state(user.id, p.id)
                    if p_state and p_state.status != "mastered" and p_state.mastery < 0.50:
                        prerequisite_violations += 1

            concepts_practiced_set.add(chosen.concept_id)

            # Simulate student response
            is_correct, resp_time, conf = persona.simulate_answer(
                question_difficulty=concept.difficulty if concept else 0.5
            )

            # Record evidence in database
            await self.learner_service.record_evidence(
                user_id=user.id,
                concept_id=chosen.concept_id,
                is_correct=is_correct,
                difficulty=concept.difficulty if concept else 0.5,
                course_id=course_id,
                response_time_ms=resp_time,
            )
            await self.session.commit()

        # Compute final progress
        progress = await self.learner_service.get_learner_course_progress(user.id, course_id)
        avg_mastery = (
            sum(cs.mastery for cs in progress.concept_states) / len(progress.concept_states)
            if progress.concept_states
            else 0.0
        )

        return EvaluationBenchmarkResult(
            persona_name=persona.name,
            total_steps=steps,
            prerequisite_violations=prerequisite_violations,
            next_concept_accuracy=1.0 - (prerequisite_violations / max(1, steps)),
            concepts_practiced=len(concepts_practiced_set),
            final_mastery_average=round(avg_mastery, 3),
        )
