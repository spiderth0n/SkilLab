"""Source adapters for the existing MCP/HTTP doors. All adapters are stubs with sample data."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class SourceItem:
    """One readable item in a source: a shared conversation, a commit, a file or a test run."""

    ref: str
    kind: str            # conversation | code | commits | tests
    text: str = ""       # content read from the source; held in memory only, never stored verbatim
    meta: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SourceInfo:
    source_id: str
    title: str
    via: str             # mcp | http | local
    endpoint: str        # which existing door it uses
    item_kind: str


SOURCES: dict[str, SourceInfo] = {
    "router-conversations": SourceInfo("router-conversations", "Shared Router conversations and sessions", "http",
                                       "Router HTTP /v1/sessions (or MCP)", "conversation"),
    "hub-skills": SourceInfo("hub-skills", "Skills you added to the hub library", "http",
                             "hub HTTP API / MCP search_skills, show", "code"),
    "test-runs": SourceInfo("test-runs", "Your past SkilLab-test runs and cases", "mcp",
                            "SkilLab-test MCP tools", "tests"),
    "local-git": SourceInfo("local-git", "Selected local repositories and commit history", "local",
                            "local folder / git log (read-only)", "commits"),
    "supporting-tools": SourceInfo("supporting-tools", "Selected past work from supporting tools (SupTools)", "mcp",
                                   "supporting tools' MCP/HTTP endpoints", "code"),
}

_SAMPLES: dict[str, list[SourceItem]] = {
    "router-conversations": [
        SourceItem("conv-001", "conversation",
                   "Write a Python function to parse a CSV. Use snake_case, add type hints, and raise ValueError on bad rows."),
        SourceItem("conv-002", "conversation",
                   "Review this PR. Context: small CLI. Constraints: no new dependencies. Give a short checklist."),
    ],
    "hub-skills": [
        SourceItem("skill/csv-analyzer", "code",
                   "def summarize_rows(rows):\n    # count missing values per column\n    try:\n        return len(rows)\n"
                   "    except ValueError as exc:\n        raise RuntimeError('bad rows') from exc\n"),
    ],
    "test-runs": [
        SourceItem("run-017", "tests", "def test_summarize_rows_counts_missing():\n    assert summarize_rows([]) == 0\n"),
    ],
    "local-git": [
        SourceItem("commit/abc1234", "commits", "Fix CSV parser to reject empty headers"),
        SourceItem("commit/def5678", "commits", "Add tests for the summary output"),
    ],
    "supporting-tools": [
        SourceItem("tool/notes-3", "code", "class ReportBuilder:\n    pass\n"),
    ],
}


class SourceAdapter(Protocol):
    info: SourceInfo

    def list_items(self) -> list[str]: ...

    def read(self, item_ref: str) -> SourceItem: ...


class StubAdapter:
    """Sample-data adapter. TODO: replace with real MCP/HTTP clients for each door (read-only, local)."""

    def __init__(self, info: SourceInfo):
        self.info = info

    def list_items(self) -> list[str]:
        return [i.ref for i in _SAMPLES.get(self.info.source_id, [])]

    def read(self, item_ref: str) -> SourceItem:
        for item in _SAMPLES.get(self.info.source_id, []):
            if item.ref == item_ref:
                return item
        raise KeyError(f"{item_ref!r} not found in {self.info.source_id}")


def get_adapter(source_id: str) -> StubAdapter:
    if source_id not in SOURCES:
        raise KeyError(f"unknown source {source_id!r}; known: {', '.join(SOURCES)}")
    return StubAdapter(SOURCES[source_id])
