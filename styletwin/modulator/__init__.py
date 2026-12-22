"""SkilLab-modulator: turn captured style signals into a Style Profile and a Proficiency Vector."""

from .candidates import CandidateSkill, propose
from .modulate import modulate
from .proficiency import DIMENSIONS, ProficiencyVector
from .profile import StyleConflict, StyleProfile, StyleTrait

__all__ = [
           "DIMENSIONS",
           "CandidateSkill",
           "ProficiencyVector",
           "StyleConflict",
           "StyleProfile",
           "StyleTrait",
           "modulate",
           "propose",
]
