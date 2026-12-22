"""Candidate skills proposed from the profile and proficiency vector."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .proficiency import ProficiencyVector
from .profile import StyleProfile


@dataclass
class CandidateSkill:
    skill_id: str
    title: str
    rationale: str
    score: float                    # 0..1 fit for this user
    accepted: bool | None = None    # set by the user in the dashboard step

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def propose(profile: StyleProfile, prof: ProficiencyVector, limit: int = 5) -> list[CandidateSkill]:
    """Rank candidate skills. Skeleton scoring: lower proficiency in an area raises the matching helper's score.

    TODO: score against the real SkilLab-SKILLS catalog and the user's confirmed preferences.
    """
    s = prof.scores
    kinds = {t.kind for t in profile.traits}
    raw = [
        ("prompt-cleaner", 0.4 + 0.6 * (1 - s["prompting"]), "prompting level is " + prof.prompting_level),
        ("style-coder", 0.3 + 0.5 * s["coding"], "coding habits observed" if "naming" in kinds else "few coding signals"),
        ("style-author", 0.3 + 0.4 * s["writing"], "writing and commit voice signals"),
        ("style-reviewer", 0.3 + 0.4 * s["review"], "error-handling and test signals"),
        ("style-tester", 0.2 + 0.5 * s["testing"], "test style signals" if "test_style" in kinds else "no test signals yet"),
    ]
    out = [CandidateSkill(skill_id=k, title=k.replace("-", " ").title(), rationale=why, score=round(min(1.0, sc), 3))
           for k, sc, why in raw]
    out.sort(key=lambda c: (-c.score, c.skill_id))
    return out[:limit]
