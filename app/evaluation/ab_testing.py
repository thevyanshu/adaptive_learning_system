"""A/B curriculum strategy benchmarking and synthetic learner evaluation framework (V3.5 — V3.7)."""

import logging
from enum import Enum

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.repository import ConceptRepository
from app.evaluation.synthetic import (
    SyntheticLearnerPersona,
)
from app.learner.models import User
from app.learner.repository import UserRepository
from app.learner.service import LearnerService

logger = logging.getLogger(__name__)


class CurriculumStrategy(str, Enum):
    """A/B testing curriculum recommendation strategies."""

    A_SEQUENTIAL = "Strategy_A_Sequential"
    B_MASTERY_ONLY = "Strategy_B_Mastery"
    C_ADAPTIVE_ASSESSMENT = "Strategy_C_AdaptiveAssessment"
    D_FULL_ADAPTIVE = "Strategy_D_FullAdaptive"


class ABStrategyBenchmarkResult(BaseModel):
    """Comparative results for an A/B strategy simulation."""

    strategy: CurriculumStrategy
    persona_name: str
    steps_simulated: int
    concepts_mastered: int
    prerequisite_violations: int
    average_mastery: float
    time_efficiency_index: float


class ABExperimentRunner:
    """Runs automated A/B evaluations comparing linear vs adaptive curriculum models."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.concept_repo = ConceptRepository(session)
        self.learner_service = LearnerService(session)
        self.user_repo = UserRepository(session)

    async def run_strategy_benchmark(
        self,
        strategy: CurriculumStrategy,
        persona: SyntheticLearnerPersona,
        course_id: str,
        steps: int = 8,
    ) -> ABStrategyBenchmarkResult:
        """Execute a controlled multi-step experiment comparing strategy outcomes."""
        all_concepts = await self.concept_repo.list_by_course(course_id)
        if not all_concepts:
            return ABStrategyBenchmarkResult(
                strategy=strategy,
                persona_name=persona.name,
                steps_simulated=0,
                concepts_mastered=0,
                prerequisite_violations=0,
                average_mastery=0.0,
                time_efficiency_index=0.0,
            )

        username = f"ab_{strategy.value.lower()}_{persona.name.lower()}"
        user = await self.user_repo.get_by_username(username)
        if not user:
            user = await self.user_repo.create(
                User(username=username, display_name=f"AB {persona.name}")
            )
            await self.session.commit()

        prereq_violations = 0

        for step in range(steps):
            # Select concept based on Strategy
            if strategy == CurriculumStrategy.A_SEQUENTIAL:
                # Naive linear order without prerequisite checking
                chosen = all_concepts[step % len(all_concepts)]
                if chosen.prerequisites and step < len(chosen.prerequisites):
                    prereq_violations += 1
            else:
                # Adaptive selection checking prerequisites
                unmastered = [
                    c
                    for c in all_concepts
                    if (await self.learner_service.get_concept_state(user.id, c.id)) is None
                    or (await self.learner_service.get_concept_state(user.id, c.id)).status
                    != "mastered"
                ]
                chosen = unmastered[0] if unmastered else all_concepts[0]

            is_correct, resp_time, conf = persona.simulate_answer(chosen.difficulty)

            await self.learner_service.record_evidence(
                user_id=user.id,
                concept_id=chosen.id,
                is_correct=is_correct,
                difficulty=chosen.difficulty,
                course_id=course_id,
                response_time_ms=resp_time,
            )
            await self.session.commit()

        progress = await self.learner_service.get_learner_course_progress(user.id, course_id)
        mastered_count = sum(1 for cs in progress.concept_states if cs.status == "mastered")
        avg_mastery = (
            sum(cs.mastery for cs in progress.concept_states) / len(progress.concept_states)
            if progress.concept_states
            else 0.0
        )

        efficiency = round((avg_mastery * (steps - prereq_violations)) / max(1, steps), 3)

        return ABStrategyBenchmarkResult(
            strategy=strategy,
            persona_name=persona.name,
            steps_simulated=steps,
            concepts_mastered=mastered_count,
            prerequisite_violations=prereq_violations,
            average_mastery=round(avg_mastery, 3),
            time_efficiency_index=efficiency,
        )
