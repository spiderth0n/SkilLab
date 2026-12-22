"""Style Profile: per-trait values with confidence, plus style conflicts."""

from __future__ import annotations

import datetime as _dt
from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA_VERSION = "0.1.0"
RUNTIME_POLICIES = ("off", "suggest-only", "apply-with-confirm", "auto-apply-in-scope")


@dataclass
class StyleTrait:
    """The dominant value for one signal kind, with a confidence in 0..1 and how many signals support it."""

    kind: str
    value: str
    confidence: float
    support: int = 0
    alternatives: dict[str, float] = field(default_factory=dict)   # other observed values -> share of weight

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StyleConflict:
    """Contradictory signals for one trait, for the user to resolve in the dashboard step."""

    kind: str
    values: list[str]
    sources: list[str]
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StyleProfile:
    profile_id: str
    traits: list[StyleTrait] = field(default_factory=list)
    conflicts: list[StyleConflict] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)          # opted-in source ids that contributed
    runtime_policy: str = "suggest-only"                       # see docs/style-twin/guardrails.md
    schema_version: str = SCHEMA_VERSION
    created_at: str = field(default_factory=lambda: _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds")
                            .replace("+00:00", "Z"))

    def summary(self) -> str:
        parts = [f"{t.kind}: {t.value} ({t.confidence:.2f})" for t in self.traits]
        return "; ".join(parts) if parts else "no style traits captured yet"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
