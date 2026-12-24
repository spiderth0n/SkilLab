"""Style signal extraction (skeleton heuristics on sample data)."""

from __future__ import annotations

import re

from .signals import Provenance, StyleSignal
from .sources import SourceItem

_SNAKE = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")
_CAMEL = re.compile(r"\b[a-z]+(?:[A-Z][a-z0-9]+)+\b")
_KEBAB = re.compile(r"\b[a-z]+(?:-[a-z0-9]+)+\b")


def _native_structure(text: str) -> bool | None:
    """The Language Engine (SkilLab-Lingo) on a conversation that is not in English; None when it is off, absent or not needed."""
    try:
        from skillab_lingo import interview, load_config
    except ImportError:
        return None
    return interview.structured(text) if load_config()["enabled"] else None


# This is ugly but it works, don't refactor it without tests: naming style is three regexes, and comments
# are counted only when a line starts with # or //, so a trailing comment is missed. The TODO below still stands.
def extract(item: SourceItem, prov: Provenance) -> list[StyleSignal]:
    """Derive StyleSignals from one item. Only short labels are kept, never the item's text.

    TODO: replace the regex heuristics with proper parsers (AST for code, tokenizers for prose).
    """
    t = item.text
    out: list[StyleSignal] = []

    def add(kind: str, value: str, weight: float = 1.0) -> None:
        out.append(StyleSignal(kind=kind, value=value, weight=weight, provenance=prov))

    counts = {"snake_case": len(_SNAKE.findall(t)), "camelCase": len(_CAMEL.findall(t)),
              "kebab-case": len(_KEBAB.findall(t))}
    best = max(counts, key=lambda k: counts[k])
    if counts[best]:
        add("naming", best, min(1.0, 0.5 + 0.1 * counts[best]))

    if item.kind == "code":
        comments = sum(1 for line in t.splitlines() if line.strip().startswith(("#", "//")))
        add("comments", "inline-comments" if comments else "few-comments", 0.6)
        if re.search(r"\btry\b", t) and re.search(r"\braise\b", t):
            add("error_handling", "exceptions-fail-fast", 0.8)
        if re.search(r"^class\s", t, re.MULTILINE):
            add("abstractions", "classes", 0.7)
        elif re.search(r"^def\s", t, re.MULTILINE):
            add("abstractions", "functions", 0.7)
        if "    " in t:
            add("formatting", "4-space-indent", 0.6)

    if item.kind == "tests":
        add("test_style", "unit-tests-with-assert" if "assert" in t else "test-cases", 0.8)

    if item.kind == "commits":
        first = t.strip().splitlines()[0] if t.strip() else ""
        verb = first.split(" ")[0].lower() if first else ""
        if re.match(r"^(feat|fix|docs|test|chore)(\(.+\))?:", first.lower()):
            add("commit_voice", "conventional-commits", 0.9)
        elif verb in ("fix", "add", "remove", "update", "refactor", "use", "make"):
            add("commit_voice", "imperative", 0.8)
        elif verb.endswith("ed"):
            add("commit_voice", "past-tense", 0.8)

    if item.kind == "conversation":
        structured = any(w in t.lower() for w in ("context:", "constraints:", "type hints", "checklist")) or bool(_native_structure(t))
        add("prompting", "structured-with-constraints" if structured else "short-plain", 0.8)
        if "raise" in t.lower() or "valueerror" in t.lower():
            add("error_handling", "exceptions-fail-fast", 0.6)
    return out
