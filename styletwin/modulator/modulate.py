"""Modulation: signals -> Style Profile + Proficiency Vector + conflicts + candidate skills."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Any

from ..audit import record
from .candidates import propose_with_note
from .proficiency import estimate
from .profile import StyleConflict, StyleProfile, StyleTrait

CONFLICT_SHARE = 0.3   # a runner-up value with at least this share of the weight is a conflict


def _traits(signals: list[dict[str, Any]]) -> tuple[list[StyleTrait], list[StyleConflict]]:
    by_kind: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    srcs: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for s in signals:
        by_kind[s["kind"]][s["value"]] += float(s.get("weight", 1.0))
        prov = s.get("provenance") or {}
        if prov.get("source_id"):
            srcs[s["kind"]][s["value"]].add(prov["source_id"])
    traits: list[StyleTrait] = []
    conflicts: list[StyleConflict] = []
    for kind in sorted(by_kind):
        vals = by_kind[kind]
        total = sum(vals.values()) or 1.0
        ranked = sorted(vals.items(), key=lambda kv: (-kv[1], kv[0]))
        top, top_w = ranked[0]
        support = sum(1 for s in signals if s["kind"] == kind and s["value"] == top)
        confidence = round(top_w / total * min(1.0, 0.4 + 0.2 * support), 3)
        traits.append(StyleTrait(kind=kind, value=top, confidence=confidence, support=support,
                                 alternatives={v: round(w / total, 3) for v, w in ranked[1:]}))
        rivals = [v for v, w in ranked[1:] if w / total >= CONFLICT_SHARE]
        if rivals:
            involved = sorted(set().union(*(srcs[kind][v] for v in [top, *rivals])))
            conflicts.append(StyleConflict(kind=kind, values=[top, *rivals], sources=involved,
                                           note="signals disagree; ask the user which value to keep"))
    return traits, conflicts


def modulate(signals: list[dict[str, Any]]) -> dict[str, Any]:
    """Build the profile, proficiency vector and ranked candidates from captured signals (list of dicts)."""
    traits, conflicts = _traits(signals)
    sources = sorted({(s.get("provenance") or {}).get("source_id", "") for s in signals} - {""})
    pid = "sp-" + hashlib.sha256(json.dumps(signals, sort_keys=True).encode()).hexdigest()[:10]
    profile = StyleProfile(profile_id=pid, traits=traits, conflicts=conflicts, sources=sources)
    prof = estimate(signals)
    cands, note = propose_with_note(profile, prof)
    record("style_twin_profile_generated", outcome="ok", profile_id=pid, traits=len(traits),
           conflicts=len(conflicts), signals=len(signals))
    from .. import next_options

    consent_ids = sorted({(s.get("provenance") or {}).get("consent_id") for s in signals} - {None, ""})
    fingerprint = _linguistic_fingerprint(profile.to_dict())
    return {"status": "skeleton", "style_profile": profile.to_dict(), "consent_ids": consent_ids, "proficiency_vector": prof.to_dict(),
            "style_summary": profile.summary(), "prompting_level": prof.prompting_level,
            "candidates": [c.to_dict() for c in cands],
            **({"candidates_note": note} if note else {}),
            "next_options": next_options("modulate"),
            **({"linguistic_fingerprint": fingerprint} if fingerprint else {})}


def _linguistic_fingerprint(profile: dict[str, Any]) -> dict[str, Any] | None:
    """Hand the captured style to SkilLab-Lingo, which turns it into a linguistic fingerprint. None when Lingo is absent or off."""
    try:
        from skillab_lingo import load_config
        from skillab_lingo.language_engine import fingerprint
    except ImportError:
        return None
    return fingerprint(profile) if load_config()["enabled"] else None
