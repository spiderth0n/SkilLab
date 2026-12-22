"""Capture consent: per-source opt-in, stored locally. Nothing is captured by default."""

from __future__ import annotations

import datetime as _dt
import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def _now() -> str:
    return _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def default_home() -> Path:
    """Local state dir: $SKILLAB_STYLETWIN_HOME, else ~/.skillab/styletwin (never synced or uploaded)."""
    env = os.environ.get("SKILLAB_STYLETWIN_HOME")
    return Path(env).expanduser() if env else Path.home() / ".skillab" / "styletwin"


@dataclass
class ConsentRecord:
    """What the user agreed to capture, when, for what scope, and whether it was revoked."""

    source_id: str
    scope: list[str] = field(default_factory=list)   # item refs inside the source; [] = the whole source
    purpose: str = "build my style profile"
    granted_at: str = field(default_factory=_now)
    revoked_at: str | None = None
    consent_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    @property
    def active(self) -> bool:
        return self.revoked_at is None

    def covers(self, item_ref: str, sample: bool = False) -> bool:
        """Deny by default: only items listed in the scope are covered.

        Sample mode keeps the skeleton rule that an empty scope means every sample item.
        """
        if not self.active:
            return False
        if sample and not self.scope:
            return True
        return item_ref in self.scope

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ConsentStore:
    """JSON file of consent records under the local style-twin home."""

    def __init__(self, home: str | Path | None = None, path: str | Path | None = None):
        """home: state dir holding consent.json. path: an explicit consent file (CLI --consent)."""
        self.home = Path(home).expanduser() if home else default_home()
        self.path = Path(path).expanduser() if path else self.home / "consent.json"

    def records(self) -> list[ConsentRecord]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [ConsentRecord(**r) for r in data.get("records", [])]

    def _save(self, records: list[ConsentRecord]) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"version": 1, "records": [r.to_dict() for r in records]}, indent=2),
                             encoding="utf-8")

    def active(self) -> dict[str, ConsentRecord]:
        """Active consent per source id. Empty by default."""
        return {r.source_id: r for r in self.records() if r.active}

    def grant(self, source_id: str, scope: list[str] | None = None,
              purpose: str = "build my style profile") -> ConsentRecord:
        from ..audit import record

        recs = self.records()
        replaced = []
        for r in recs:
            if r.source_id == source_id and r.active:
                r.revoked_at = _now()  # a new grant replaces the old scope
                replaced.append(r.consent_id)
        rec = ConsentRecord(source_id=source_id, scope=list(scope or []), purpose=purpose)
        recs.append(rec)
        self._save(recs)
        if replaced:  # the replaced consent's captured signals and derived files go too
            self._purge(replaced, source_id)
        record("style_twin_consent_granted", outcome="granted", source_id=source_id, consent_id=rec.consent_id,
               scope_size=len(rec.scope))
        return rec

    def revoke(self, source_id: str) -> bool:
        from ..audit import record

        recs = self.records()
        hit = False
        revoked: list[str] = []
        for r in recs:
            if r.source_id == source_id:
                if r.active:
                    r.revoked_at = _now()
                    hit = True
                revoked.append(r.consent_id)  # every consent id this source ever had
        if hit:
            self._save(recs)
            record("style_twin_consent_revoked", outcome="revoked", source_id=source_id)
        if revoked:
            self.last_purge = self._purge(revoked, source_id)
        return hit

    def _purge(self, consent_ids: list[str], source_id: str) -> dict[str, int]:
        """Delete signals and derived artifacts captured under these consent ids; audited with counts only."""
        from ..audit import record
        from .store import purge_consent

        counts = purge_consent(self.home, consent_ids)
        record("style_twin_consent_revoked", outcome="purged", step="purge", source_id=source_id,
               consent_ids=len(consent_ids), **counts)
        return counts
