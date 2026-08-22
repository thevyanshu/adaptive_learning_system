"""Activity type taxonomy and cognitive gap activity selection engine (V2.4)."""

from enum import Enum

from pydantic import BaseModel


class ActivityType(str, Enum):
    """Supported multimodal learning activity types."""

    EXPLANATION = "explanation"
    WORKED_EXAMPLE = "worked_example"
    FLASHCARD = "flashcard"
    MCQ = "mcq"
    SHORT_ANSWER = "short_answer"
    CODING_EXERCISE = "coding_exercise"
    SCENARIO = "scenario"
    MINI_PROJECT = "mini_project"


class ActivityDescriptor(BaseModel):
    """Descriptor of a selected activity and pedagogical justification."""

    activity_type: ActivityType
    target_dimension: str  # "recall", "application", "analysis", "remediation"
    estimated_duration_minutes: int
    rationale: str


class ActivitySelector:
    """Intelligently selects the highest-value activity format targeting learner gaps."""

    @staticmethod
    def select_optimal_activity(
        recall_mastery: float = 0.0,
        application_mastery: float = 0.0,
        analysis_mastery: float = 0.0,
        confidence: float = 0.5,
        stability: float = 1.0,
        misconception_count: int = 0,
    ) -> ActivityDescriptor:
        """Recommend the optimal activity type based on dimensional cognitive mastery."""
        # 1. Unresolved misconceptions require worked examples
        if misconception_count > 0:
            return ActivityDescriptor(
                activity_type=ActivityType.WORKED_EXAMPLE,
                target_dimension="remediation",
                estimated_duration_minutes=5,
                rationale=f"Diagnosed {misconception_count} misconceptions; worked examples clarify root conceptual model.",
            )

        # 2. Low recall (< 0.40) requires flashcards / quick MCQs
        if recall_mastery < 0.40:
            return ActivityDescriptor(
                activity_type=ActivityType.FLASHCARD if confidence < 0.40 else ActivityType.MCQ,
                target_dimension="recall",
                estimated_duration_minutes=3,
                rationale="Building foundational terminology and syntax recall.",
            )

        # 3. High recall but low application (< 0.50) requires hands-on coding exercises
        if recall_mastery >= 0.50 and application_mastery < 0.50:
            return ActivityDescriptor(
                activity_type=ActivityType.CODING_EXERCISE,
                target_dimension="application",
                estimated_duration_minutes=8,
                rationale="Bridging theory-to-application gap with interactive code writing.",
            )

        # 4. High application (>= 0.70) requires scenario-based analytical mini-projects
        if application_mastery >= 0.70:
            return ActivityDescriptor(
                activity_type=ActivityType.SCENARIO
                if analysis_mastery < 0.60
                else ActivityType.MINI_PROJECT,
                target_dimension="analysis",
                estimated_duration_minutes=15,
                rationale="Challenging high-mastery learner with real-world architecture scenarios.",
            )

        # Default standard assessment
        return ActivityDescriptor(
            activity_type=ActivityType.SHORT_ANSWER,
            target_dimension="application",
            estimated_duration_minutes=5,
            rationale="Verifying conceptual understanding through short explanations.",
        )
