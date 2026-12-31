"""Candidate skills proposed from the profile: real SkilLab-SKILLS library skills.

The profile's style traits are turned into short search phrases, and those phrases are matched (BM25-style,
standard library only, offline) against the 1,384-skill library: the SkilLab-SKILLS checkout
($SKILLAB_SKILLS_PATH, the root submodule, or a sibling checkout) or, failing that, the Router's bundled
skill index. Every candidate is a real library id. When no library can be read, or no library skill matches
the profile, the list is empty and the modulator output carries a short ``candidates_note`` saying why.
"""

from __future__ import annotations

import gzip
import json
import math
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from .proficiency import ProficiencyVector
from .profile import StyleProfile

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class CandidateSkill:
    skill_id: str
    title: str
    rationale: str
    score: float                    # 0..1 fit for this user
    accepted: bool | None = None    # set by the user in the dashboard step

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Search phrases for each style-trait kind (what the trait is about), plus phrases for specific trait values.
KIND_QUERIES: dict[str, str] = {
    "naming": "naming conventions code style readability",
    "comments": "code comments docstrings",
    "commit_voice": "commit messages git commits",
    "error_handling": "error handling exceptions debugging",
    "abstractions": "refactoring simplification readability",
    "formatting": "code formatting formatter indentation",
    "test_style": "unit tests testing",
    "prompting": "llm prompt engineering improve prompts",
}
# Words that only count when they appear in a skill's id or name: in descriptions they are too ambiguous
# ("commit" in "before you commit to it", "prompt" in image-model prompts, "style" in visual styles).
NAME_ONLY = frozenset({"commit", "prompt", "style", "message", "constraint", "structure", "convention"})

VALUE_QUERIES: dict[str, str] = {
    "snake_case": "python",
    "unit-tests-with-assert": "unit tests",
    "conventional-commits": "commit messages",
    "structured-with-constraints": "prompt structure constraints",
}
# Proficiency dimensions add a little weight to the matching area.
DIM_QUERIES: dict[str, str] = {
    "coding": "python code",
    "review": "code review",
    "testing": "unit tests",
    "writing": "writing edit",
    "architecture": "software architecture",
    "prompting": "prompts",
}

STOP = frozenset(["a", "an", "and", "or", "of", "to", "for", "in", "on", "with", "your", "you", "use", "when", "this", "that", "is", "are", "be", "by", "as", "it", "from", "at", "any", "all", "can", "user", "users", "help", "need", "skill", "skills", "request", "requests", "using", "used", "into", "if", "not", "do", "does", "my", "me", "we", "our", "their", "they", "what", "how", "the", "code", "coding", "app", "apps", "build", "building", "create", "guide", "guidance", "expert", "structured", "result"])


def _toks(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z][a-z0-9+#]*", (text or "").lower().replace("-", " ").replace("_", " ")):
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in STOP and len(w) > 2:
            out.append(w)
    return out


def _manifest_paths() -> list[Path]:
    paths: list[Path] = []
    env = os.environ.get("SKILLAB_SKILLS_PATH")
    if env:
        p = Path(env).expanduser()
        paths += [p / "skills.manifest.json", p]
    paths += [ROOT / "skills" / "skills.manifest.json", ROOT.parent / "SkilLab-SKILLS" / "skills.manifest.json"]
    return paths


def _index_paths() -> list[Path]:
    paths: list[Path] = []
    router = sys.modules.get("skillab_router")   # the Router ships the same library as a bundled index
    if router is not None and getattr(router, "__file__", None):
        paths.append(Path(router.__file__).resolve().parent / "data" / "catalog.json.gz")
    paths.append(ROOT / "router" / "src" / "skillab_router" / "data" / "catalog.json.gz")
    return paths


@lru_cache(maxsize=4)
def load_library() -> tuple[tuple[dict[str, Any], ...], str]:
    """The library skills (id, name, description) and where they came from ('' when none could be read)."""
    for p in _manifest_paths():
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                skills = data["skills"] if isinstance(data, dict) else data
                return tuple({"id": s["id"], "name": s.get("name", s["id"]), "description": s.get("description", "")}
                             for s in skills), str(p)
            except (OSError, ValueError, KeyError, TypeError):
                continue
    for p in _index_paths():
        if p.is_file():
            try:
                with gzip.open(p, "rt", encoding="utf-8") as fh:
                    data = json.load(fh)
                skills = data["skills"] if isinstance(data, dict) else data
                return tuple({"id": s["id"], "name": s.get("name", s["id"]), "description": s.get("description", "")}
                             for s in skills), str(p)
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return (), ""


def _query(profile: StyleProfile, prof: ProficiencyVector) -> Counter:
    q: Counter = Counter()
    for t in profile.traits:
        w = max(0.2, float(t.confidence))
        for tok in _toks(KIND_QUERIES.get(t.kind, t.kind)):
            q[tok] += w
        for tok in _toks(VALUE_QUERIES.get(t.value, "")):
            q[tok] += 0.3 * w
    for dim, phrase in DIM_QUERIES.items():
        s = float(prof.scores.get(dim, 0.0))
        if s > 0:
            for tok in _toks(phrase):
                q[tok] += 0.25 * s
    return q


def rank_library(profile: StyleProfile, prof: ProficiencyVector, library: tuple[dict[str, Any], ...],
                 limit: int = 5) -> list[CandidateSkill]:
    q = _query(profile, prof)
    if not q or not library:
        return []
    docs: dict[str, Counter] = {}
    names: dict[str, str] = {}
    for s in library:
        c: Counter = Counter()
        names_: Counter = Counter()
        for tok in _toks(s["id"]):
            names_[tok] += 3
        for tok in _toks(s["name"]):
            names_[tok] += 3
        c.update(names_)
        # The first sentence says what the skill does; later "Use when ..." lists add noise.
        for tok in _toks(re.split(r"\.\s", s["description"], maxsplit=1)[0]):
            if tok not in NAME_ONLY or names_[tok]:
                c[tok] += 1
        docs[s["id"]] = c
        names[s["id"]] = s["name"]
    n = len(docs)
    df = Counter(tok for c in docs.values() for tok in c)
    idf = {tok: math.log(1 + (n - d + 0.5) / (d + 0.5)) for tok, d in df.items()}
    trait_terms: set[str] = set()
    for t in profile.traits:
        trait_terms |= set(_toks(KIND_QUERIES.get(t.kind, t.kind))) | set(_toks(VALUE_QUERIES.get(t.value, "")))
    # Each trait is its own small query; a skill's score is the sum of its best match per trait, so a skill
    # that fits one trait well is not buried by skills that loosely share words with several traits.
    groups: list[tuple[Counter, set[str]]] = []
    for t in profile.traits:
        g: Counter = Counter()
        w = max(0.2, float(t.confidence))
        for tok in _toks(KIND_QUERIES.get(t.kind, t.kind)):
            g[tok] += w
        for tok in _toks(VALUE_QUERIES.get(t.value, "")):
            g[tok] += 0.3 * w
        groups.append((g, set(g)))
    for dim, phrase in DIM_QUERIES.items():
        s_ = float(prof.scores.get(dim, 0.0))
        if s_ > 0:
            groups.append((Counter({tok: 0.25 * s_ for tok in _toks(phrase)}), set()))
    hits_of: dict[str, list[str]] = {}
    for sid, c in docs.items():
        hits = [tok for tok in q if c[tok]]
        # A candidate must match a term that comes from the observed style traits, not only a proficiency area.
        if hits and (set(hits) & trait_terms):
            hits_of[sid] = hits
    if not hits_of:
        return []

    def part(g: Counter, own: set[str], c: Counter) -> float:
        v = sum(g[tok] * idf.get(tok, 0.0) * (c[tok] * 2.2) / (c[tok] + 1.2) for tok in g if c[tok])
        if own and len([tok for tok in own if c[tok]]) >= 2:
            v *= 1.5     # two or more of the trait's own terms: a stronger match
        return v

    # Best skills for each trait on its own, so every observed trait gets a say ...
    picked: dict[str, float] = {}
    best_trait: dict[str, tuple[float, str]] = {}
    n_traits = len(profile.traits)
    for t, (g, own) in zip(profile.traits, groups[:n_traits]):
        per = sorted(((part(g, own, docs[sid]), sid) for sid in hits_of if any(docs[sid][tok] for tok in own)),
                     key=lambda x: (-x[0], x[1]))
        if not per or per[0][0] <= 0:
            continue
        for v, sid in per[:1]:
            if v >= 0.6 * per[0][0]:
                picked[sid] = max(picked.get(sid, 0.0), v / per[0][0])
                if sid not in best_trait or v / per[0][0] > best_trait[sid][0]:
                    best_trait[sid] = (v / per[0][0], t.kind)
    # ... and skills that fit several traits at once.
    total = {sid: sum(part(g, own, docs[sid]) for g, own in groups) for sid in hits_of}
    top_total = max(total.values()) or 1.0
    for sid in hits_of:
        rel = total[sid] / top_total
        if rel >= 0.5:
            picked[sid] = max(picked.get(sid, 0.0), rel)
            if sid not in best_trait:
                best_t = max(((part(g, own, docs[sid]), t.kind) for t, (g, own) in zip(profile.traits, groups[:n_traits])), key=lambda x: x[0])
                if best_t[0] > 0:
                    best_trait[sid] = (rel, best_t[1])
    ranked = sorted(picked.items(), key=lambda kv: (-kv[1], -total[kv[0]] / top_total, kv[0]))
    # A second skill for the same observed trait (or same name family) only fills a spare slot.
    order: list[tuple[str, float]] = []
    spare: list[tuple[str, float]] = []
    families: set[str] = set()
    seen_traits: set[str] = set()
    for sid, sc in ranked:
        fam = " ".join(_toks(names[sid])[:2]) or sid
        tkind = best_trait[sid][1] if sid in best_trait else None
        dup = (tkind in seen_traits) if tkind is not None else (fam in families)
        (spare if dup else order).append((sid, sc))
        families.add(fam)
        if tkind is not None:
            seen_traits.add(tkind)
    order = (order + spare)[:limit]
    out = []
    for sid, sc in order:
        why = "matches your style signals: " + ", ".join(sorted(hits_of[sid]))
        if sid in best_trait:
            why += f" ({best_trait[sid][1].replace('_', ' ')})"
        out.append(CandidateSkill(skill_id=sid, title=names[sid], rationale=why, score=round(min(1.0, sc), 3)))
    return out


def propose_with_note(profile: StyleProfile, prof: ProficiencyVector,
                      limit: int = 5) -> tuple[list[CandidateSkill], str]:
    """Ranked real library skills for this profile, plus a note (empty when candidates were found)."""
    library, _src = load_library()
    if not library:
        return [], ("no SkilLab-SKILLS library found (set SKILLAB_SKILLS_PATH to a SkilLab-SKILLS checkout); "
                    "no candidate skills proposed")
    if not profile.traits:
        return [], "no style traits captured yet; no candidate skills proposed"
    cands = rank_library(profile, prof, library, limit)
    if not cands:
        return [], "no library skill matched this profile's style signals"
    return cands, ""


def propose(profile: StyleProfile, prof: ProficiencyVector, limit: int = 5) -> list[CandidateSkill]:
    """Rank real library skills for this profile (empty when nothing matches)."""
    return propose_with_note(profile, prof, limit)[0]
