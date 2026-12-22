"""Unit tests for the style-twin skeleton (stdlib only): python -m pytest -q tests"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from styletwin.capture import ConsentStore, StyleSignal, capture
from styletwin.modulator import modulate


@pytest.fixture(autouse=True)
def _audit_off(monkeypatch, tmp_path):
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "off")
    monkeypatch.setenv("SKILLAB_AUDIT_LOG_DIR", str(tmp_path / "audit"))


def test_nothing_captured_by_default(tmp_path):
    res = capture(ConsentStore(tmp_path), sample=True)
    assert res["count"] == 0 and res["sources_read"] == []
    assert all(s["reason"] == "not opted in" for s in res["skipped"])


def test_opt_in_scope_and_revoke(tmp_path):
    store = ConsentStore(tmp_path)
    store.grant("local-git", scope=["commit/abc1234"])
    res = capture(store, sample=True)
    assert res["sources_read"] == ["local-git"]
    assert {s["provenance"]["item_ref"] for s in res["signals"]} == {"commit/abc1234"}
    assert all(s["provenance"]["consent_id"] for s in res["signals"])
    assert store.revoke("local-git")
    assert capture(store, sample=True)["count"] == 0


def test_unknown_signal_kind_rejected():
    with pytest.raises(ValueError):
        StyleSignal(kind="mood", value="x")


def test_modulate_profile_vector_candidates(tmp_path):
    store = ConsentStore(tmp_path)
    for sid in ("router-conversations", "hub-skills", "test-runs", "local-git"):
        store.grant(sid)
    sig = capture(store, sample=True)["signals"]
    res = modulate(sig)
    p, v = res["style_profile"], res["proficiency_vector"]
    assert p["traits"] and all(0 <= t["confidence"] <= 1 for t in p["traits"])
    assert all(0 <= x <= 1 for x in list(v["scores"].values()) + list(v["confidence"].values()))
    assert v["prompting_level"] in ("beginner", "intermediate", "advanced")
    scores = [c["score"] for c in res["candidates"]]
    assert scores == sorted(scores, reverse=True) and res["next_options"]


def test_conflict_detected():
    sig = [{"kind": "naming", "value": "snake_case", "weight": 1.0, "provenance": {"source_id": "a"}},
           {"kind": "naming", "value": "camelCase", "weight": 1.0, "provenance": {"source_id": "b"}}]
    conflicts = modulate(sig)["style_profile"]["conflicts"]
    assert conflicts and conflicts[0]["kind"] == "naming" and set(conflicts[0]["sources"]) == {"a", "b"}


def test_schemas_are_valid_json():
    for name in ("style-profile", "proficiency-vector"):
        data = json.loads((ROOT / "docs" / "style-twin" / "schemas" / f"{name}.schema.json").read_text())
        assert data["type"] == "object"
