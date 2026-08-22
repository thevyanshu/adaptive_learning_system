"""Concept recommendation engine with structured, explainable decision factors and prerequisite safety (V1.4)."""

import logging

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept
from app.curriculum.repository import ConceptRepository
from app.learner.models import UserConceptState

logger = logging.getLogger(__name__)


class RecommendationReasonSchema(BaseModel):
    """Structured explainable recommendation reason model."""

    concept: str = Field(description="Concept slug")
    concept_id: str = Field(description="Concept UUID")
    concept_name: str = Field(description="Concept display name")
    score: float = Field(ge=0.0, le=1.0, description="Recommendation priority score (0.0 to 1.0)")
    priority_level: str = Field(description="'URGENT', 'HIGH', 'MEDIUM', 'LOW', 'BLOCKED'")
    is_blocked: bool = Field(
        default=False, description="True if blocked by unsatisfied prerequisites"
    )
    reasons: list[str] = Field(
        default_factory=list,
        description="Itemized structured reasons justifying this recommendation",
    )
    summary: str = Field(description="One-sentence human-readable explanation")


class ConceptRecommender:
    """Computes ranked concept recommendations with explainable multi-factor justifications and prerequisite safety."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.concept_repo = ConceptRepository(session)

    async def recommend_concepts(
        self,
        user_id: str,
        course_id: str,
        limit: int = 5,
    ) -> list[RecommendationReasonSchema]:
        """Rank and return concepts with structured explainable reasons and strict prerequisite safety."""
        all_concepts = await self.concept_repo.list_by_course(course_id)

        # Query user states in this course
        state_stmt = (
            select(UserConceptState)
            .join(Concept, UserConceptState.concept_id == Concept.id)
            .where(
                UserConceptState.user_id == user_id,
                Concept.topic.has(course_id=course_id),
            )
        )
        state_res = await self.session.execute(state_stmt)
        states_by_concept = {s.concept_id: s for s in state_res.scalars().all()}

        recommendations: list[RecommendationReasonSchema] = []

        for concept in all_concepts:
            state = states_by_concept.get(concept.id)
            mastery = state.mastery if state else 0.0
            status = state.status if state else "unlearned"
            attempts = state.attempt_count if state else 0
            correct = state.correct_count if state else 0

            if status == "mastered":
                continue

            reasons: list[str] = []
            score = 0.0
            is_blocked = False

            # 1. Prerequisite Readiness Factor
            prereqs = concept.prerequisites
            if not prereqs:
                reasons.append("prerequisite importance=foundational (no prereqs)")
                score += 0.35
            else:
                unsatisfied_prereqs: list[str] = []
                for p in prereqs:
                    p_state = states_by_concept.get(p.id)
                    p_mastery = p_state.mastery if p_state else 0.0
                    p_status = p_state.status if p_state else "unlearned"
                    if p_status != "mastered" and p_mastery < 0.50:
                        unsatisfied_prereqs.append(f"{p.name} (mastery={p_mastery:.2f})")

                if unsatisfied_prereqs:
                    is_blocked = True
                    for up in unsatisfied_prereqs:
                        reasons.append(f"blocked_by_prerequisite: {up}")
                    score += 0.05
                else:
                    reasons.append("prerequisite importance=high (all satisfied)")
                    score += 0.35

            # 2. Mastery Gap Factor
            reasons.append(f"mastery={mastery:.2f}")
            score += (1.0 - mastery) * 0.35

            # 3. Assessment Weakness / Review Factor
            recent_weakness = False
            if status == "needs_review":
                reasons.append("recent assessment weakness=true")
                reasons.append("status=needs_review")
                score += 0.25
                recent_weakness = True
            elif attempts > 0 and correct / attempts < 0.60:
                reasons.append("recent assessment weakness=true")
                score += 0.15
                recent_weakness = True
            else:
                reasons.append("recent assessment weakness=false")

            # 4. Determine Priority Level and Penalize if Blocked
            if is_blocked:
                priority = "BLOCKED"
                score = min(0.20, score)
                summary = f"'{concept.name}' is blocked until prerequisite {unsatisfied_prereqs[0]} is practiced."
            else:
                score = round(min(1.0, max(0.0, score)), 2)
                if score >= 0.70:
                    priority = "URGENT" if recent_weakness else "HIGH"
                elif score >= 0.40:
                    priority = "MEDIUM"
                else:
                    priority = "LOW"

                if status == "needs_review":
                    summary = (
                        f"'{concept.name}' requires review after recent assessment difficulties."
                    )
                elif not prereqs:
                    summary = f"'{concept.name}' is an essential foundational concept."
                elif score >= 0.75:
                    summary = f"High priority: Prerequisites for '{concept.name}' are met and mastery is {int(mastery * 100)}%."
                else:
                    topic_name = concept.topic.name if concept.topic else "curriculum"
                    summary = f"Recommended step in '{topic_name}' sequence."

            recommendations.append(
                RecommendationReasonSchema(
                    concept=concept.slug,
                    concept_id=concept.id,
                    concept_name=concept.name,
                    score=score,
                    priority_level=priority,
                    is_blocked=is_blocked,
                    reasons=reasons,
                    summary=summary,
                )
            )

        # Sort recommendations by score descending (unblocked high priority first)
        recommendations.sort(key=lambda r: r.score, reverse=True)
        return recommendations[:limit]
