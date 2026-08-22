"""Synthetic learner simulation personas for offline curriculum evaluation (V1.9)."""

import random
from dataclasses import dataclass


@dataclass
class SyntheticLearnerPersona:
    """Simulated student profile with distinct cognitive performance traits."""

    name: str
    base_accuracy: float
    confidence_bias: float  # -0.3 to +0.3
    average_response_time_ms: float
    misconception_rate: float

    def simulate_answer(self, question_difficulty: float) -> tuple[bool, float, float]:
        """Simulate student answer: returns (is_correct, response_time_ms, self_reported_confidence)."""
        # Probability of correctness decreases as difficulty exceeds ability
        prob_correct = max(0.05, min(0.95, self.base_accuracy - (question_difficulty - 0.5) * 0.4))
        is_correct = random.random() < prob_correct

        # Response time varies around average
        resp_time = max(1500.0, self.average_response_time_ms + random.uniform(-1000.0, 1000.0))

        # Self-reported confidence
        perceived_ability = prob_correct + self.confidence_bias
        confidence = max(0.1, min(1.0, perceived_ability + random.uniform(-0.1, 0.1)))

        return is_correct, round(resp_time, 1), round(confidence, 2)


# Predefined Evaluation Personas
FAST_LEARNER = SyntheticLearnerPersona(
    name="FastLearner",
    base_accuracy=0.90,
    confidence_bias=0.05,
    average_response_time_ms=3000.0,
    misconception_rate=0.05,
)

STRUGGLING_LEARNER = SyntheticLearnerPersona(
    name="StrugglingLearner",
    base_accuracy=0.45,
    confidence_bias=-0.10,
    average_response_time_ms=12000.0,
    misconception_rate=0.40,
)

OVERCONFIDENT_LEARNER = SyntheticLearnerPersona(
    name="OverconfidentLearner",
    base_accuracy=0.55,
    confidence_bias=0.35,
    average_response_time_ms=5000.0,
    misconception_rate=0.25,
)

DILIGENT_NOVICE = SyntheticLearnerPersona(
    name="DiligentNovice",
    base_accuracy=0.75,
    confidence_bias=0.0,
    average_response_time_ms=7000.0,
    misconception_rate=0.15,
)
