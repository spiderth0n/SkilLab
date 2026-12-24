"""Capture on a conversation that is not in English, with the Language Engine (SkilLab-Lingo) on and off."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "lingo" / "src")]

from styletwin.capture.extract import extract
from styletwin.capture.signals import Provenance
from styletwin.capture.sources import SourceItem

pytest.importorskip("skillab_lingo")
HINDI = "काम: रिपोर्ट लिखना\nसीमा: दो पन्ने"


def prompting(text: str) -> list[str]:
    got = extract(SourceItem("c1", "conversation", text), Provenance("vscode", "c1", "consent"))
    return [s.value for s in got if s.kind == "prompting"]


@pytest.mark.parametrize("switch, label", [("on", "structured-with-constraints"), ("off", "short-plain")])
def test_a_set_out_hindi_prompt(monkeypatch, tmp_path, switch, label):
    monkeypatch.setenv("SKILLAB_LANGUAGE_ENGINE", switch)
    monkeypatch.setenv("SKILLAB_LANGUAGE_ENGINE_CONFIG", str(tmp_path / "le.json"))
    assert prompting(HINDI) == [label]
    assert prompting("मेरे लिए रिपोर्ट लिखो") == ["short-plain"]
    assert prompting("Context: a shop. Write a report") == ["structured-with-constraints"]      # English is as before
