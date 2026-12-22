"""Proficiency Vector: named dimensions scored 0..1, including the deciphered prompting level."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

DIMENSIONS = ("prompting", "coding", "writing", "review", "testing", "architecture")
PROMPTING_LEVELS = ("beginner", "intermediate", "advanced")


@dataclass
class ProficiencyVector:
    scores: dict[str, float] = field(default_factory=lambda: {d: 0.0 for d in DIMENSIONS})
    confidence: dict[str, float] = field(default_factory=lambda: {d: 0.0 for d in DIMENSIONS})
    prompting_level: str = "beginner"

    def __post_init__(self) -> None:
        for d in DIMENSIONS:
            self.scores[d] = max(0.0, min(1.0, float(self.scores.get(d, 0.0))))
            self.confidence[d] = max(0.0, min(1.0, float(self.confidence.get(d, 0.0))))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def prompting_level(score: float) -> str:
    """Map the prompting score to a level shown on the dashboard."""
    if score >= 0.7:
        return "advanced"
    if score >= 0.4:
        return "intermediate"
    return "beginner"


def estimate(signals: list[dict[str, Any]]) -> ProficiencyVector:
    """Skeleton estimate from signal kinds.

    TODO: real scoring from evidence depth (prompt structure, code complexity, testing habits).
    """
    kinds = [s["kind"] for s in signals]
    n = max(1, len(signals))
    structured = sum(1 for s in signals if s["kind"] == "prompting" and s["value"] == "structured-with-constraints")
    prompts = kinds.count("prompting")
    scores = {
        "prompting": (structured / prompts) if prompts else 0.0,
        "coding": min(1.0, sum(1 for k in kinds if k in ("naming", "error_handling", "abstractions", "formatting")) / n * 1.5),
        "writing": min(1.0, sum(1 for k in kinds if k in ("comments", "commit_voice")) / n * 2.0),
        "review": min(1.0, sum(1 for k in kinds if k in ("error_handling", "test_style")) / n * 2.0),
        "testing": min(1.0, kinds.count("test_style") / 2.0),
        "architecture": min(1.0, sum(1 for s in signals if s["kind"] == "abstractions" and s["value"] == "classes") / 2.0),
    }
    scores = {d: round(v, 3) for d, v in scores.items()}
    conf = round(min(1.0, len(signals) / 12.0), 3)
    return ProficiencyVector(scores=scores, confidence={d: conf for d in DIMENSIONS},
                             prompting_level=prompting_level(scores["prompting"]))
