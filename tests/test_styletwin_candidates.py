"""Style-twin candidates are real SkilLab-SKILLS library ids, never placeholder names."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from styletwin.modulator import candidates as cand
from styletwin.modulator import modulate

PLACEHOLDERS = {"style-coder", "style-author", "prompt-cleaner", "style-reviewer", "style-tester"}
SIGNALS = [
    {"kind": "naming", "value": "snake_case", "weight": 1.0, "provenance": {"source_id": "local-git"}},
    {"kind": "comments", "value": "few-comments", "weight": 1.0, "provenance": {"source_id": "local-git"}},
    {"kind": "error_handling", "value": "exceptions-fail-fast", "weight": 1.0, "provenance": {"source_id": "local-git"}},
    {"kind": "commit_voice", "value": "imperative", "weight": 1.0, "provenance": {"source_id": "local-git"}},
    {"kind": "prompting", "value": "structured-with-constraints", "weight": 1.0,
     "provenance": {"source_id": "router-conversations"}},
    {"kind": "test_style", "value": "unit-tests-with-assert", "weight": 1.0, "provenance": {"source_id": "test-runs"}},
]


@pytest.fixture(autouse=True)
def _audit_off(monkeypatch, tmp_path):
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "off")
    monkeypatch.setenv("SKILLAB_AUDIT_LOG_DIR", str(tmp_path / "audit"))
    cand.load_library.cache_clear()
    yield
    cand.load_library.cache_clear()


def _library_ids() -> set[str]:
    lib, src = cand.load_library()
    assert lib and src, "the SkilLab-SKILLS library should be readable from the root checkout"
    return {s["id"] for s in lib}


def test_candidates_are_real_library_skills():
    ids = _library_ids()
    assert len(ids) > 1000
    res = modulate(SIGNALS)
    got = [c["skill_id"] for c in res["candidates"]]
    assert got, res
    assert all(g in ids for g in got), got
    assert not (set(got) & PLACEHOLDERS)
    assert "candidates_note" not in res
    scores = [c["score"] for c in res["candidates"]]
    assert scores == sorted(scores, reverse=True)


def test_candidates_follow_the_profile_traits():
    got = {c["skill_id"] for c in modulate(SIGNALS)["candidates"]}
    # commit voice, comments and tests were observed, so matching library skills are proposed
    assert got & {"commit-craft", "git-diff-summary", "commitkit"}
    # any real comments-related library skill counts (tidy-comments or address-github-comments)
    assert got & {"tidy-comments", "address-github-comments"}
    assert all(g in _library_ids() for g in got), got
    assert got & {"jest-unit-testing", "vitest-unit-testing", "test-driven-development"}


def test_no_traits_gives_empty_list_and_note():
    res = modulate([])
    assert res["candidates"] == []
    assert "no candidate" in res["candidates_note"] or "no style traits" in res["candidates_note"]


def test_missing_library_gives_empty_list_and_note(monkeypatch, tmp_path):
    monkeypatch.setattr(cand, "_manifest_paths", lambda: [tmp_path / "missing.json"])
    monkeypatch.setattr(cand, "_index_paths", lambda: [tmp_path / "missing.json.gz"])
    cand.load_library.cache_clear()
    res = modulate(SIGNALS)
    assert res["candidates"] == []
    assert "library" in res["candidates_note"]
    json.dumps(res)
