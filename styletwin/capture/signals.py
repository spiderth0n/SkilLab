"""Typed style signals with provenance."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SIGNAL_KINDS = (
    "naming",            # snake_case, camelCase, kebab-case, descriptive vs short names
    "comments",          # comment density, docstring style, inline vs block
    "commit_voice",      # imperative, past tense, conventional-commit prefixes, length
    "error_handling",    # exceptions vs result codes, fail-fast, retries, logging
    "abstractions",      # functions, classes, composition, config-driven
    "formatting",        # indentation, line length, quotes, trailing commas
    "test_style",        # unit vs integration, naming of tests, fixtures, assertions
    "prompting",         # how the user writes prompts: length, structure, context, constraints
)


@dataclass(frozen=True)
class Provenance:
    """Where a signal came from: the opted-in source and the item inside it (never the item's content)."""

    source_id: str
    item_ref: str
    consent_id: str
    captured_at: str = ""


@dataclass
class StyleSignal:
    """One observed style trait.

    `value` is a short, derived label (for example `snake_case`), never verbatim private content.
    """

    kind: str
    value: str
    weight: float = 1.0
    provenance: Provenance | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.kind not in SIGNAL_KINDS:
            raise ValueError(f"unknown signal kind {self.kind!r}; expected one of {', '.join(SIGNAL_KINDS)}")
        self.weight = max(0.0, min(1.0, float(self.weight)))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
