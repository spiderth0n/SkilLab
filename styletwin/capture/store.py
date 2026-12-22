"""Local style-twin artifacts and deletion on consent revoke.

Capture keeps a local copy of the derived signals it produced, one file per consent id, under
<home>/signals/<consent_id>.json. Profiles written with `modulate --out FILE` are registered in
<home>/artifacts.json against the consent ids of the signals they were built from. The Router saves its
review state in <home>/review.json (or $SKILLAB_STYLETWIN_STATE) and records the consent ids of a loaded profile.

When a consent is revoked, purge_consent() deletes the cached signals, the registered profile files and the
Router's saved review state when it came from that consent id. Only derived labels are ever stored, redacted
the same way the audit log redacts; raw captured text is never written.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .boundary import redact_text


def _redact(value: Any, key: str = "") -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + "-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def signals_dir(home: Path) -> Path:
    return Path(home) / "signals"


def store_signals(home: Path, signals: list[dict[str, Any]], consent_ids: list[str]) -> int:
    """Cache this run's derived signals per consent id (replacing that consent's previous cache). Returns files written."""
    by_consent: dict[str, list[dict[str, Any]]] = {cid: [] for cid in consent_ids}
    for s in signals:
        cid = (s.get("provenance") or {}).get("consent_id")
        if cid in by_consent:
            by_consent[cid].append(s)
    for cid, items in by_consent.items():
        atomic_write_json(signals_dir(home) / (cid + ".json"),
                          _redact({"consent_id": cid, "signals": items, "count": len(items)}))
    return len(by_consent)


def consent_ids_of(signals: list[dict[str, Any]]) -> list[str]:
    return sorted({(s.get("provenance") or {}).get("consent_id") for s in signals} - {None, ""})


def _artifacts_path(home: Path) -> Path:
    return Path(home) / "artifacts.json"


def register_profile(home: Path, path: Path, profile_id: str, consent_ids: list[str]) -> None:
    """Remember a saved profile file so revoking one of its consents deletes it."""
    data = _read_json(_artifacts_path(home)) or {"profiles": []}
    target = str(Path(path).expanduser().resolve())
    data["profiles"] = [p for p in data.get("profiles", []) if p.get("path") != target]
    data["profiles"].append({"path": target, "profile_id": profile_id, "consent_ids": list(consent_ids)})
    atomic_write_json(_artifacts_path(home), data)


def review_state_path(home: Path) -> Path:
    """The Router's saved review state: $SKILLAB_STYLETWIN_STATE, else <home>/review.json."""
    env = os.environ.get("SKILLAB_STYLETWIN_STATE")
    return Path(env).expanduser() if env else Path(home) / "review.json"


def purge_consent(home: Path, consent_ids: list[str]) -> dict[str, int]:
    """Delete cached signals, saved profiles and Router review state tied to these consent ids. Counts only."""
    ids = set(consent_ids)
    counts = {"signals_deleted": 0, "signal_files_deleted": 0, "profiles_deleted": 0, "review_states_deleted": 0}
    for cid in sorted(ids):
        f = signals_dir(home) / (cid + ".json")
        if f.is_file():
            data = _read_json(f) or {}
            counts["signals_deleted"] += int(data.get("count", len(data.get("signals", []))) or 0)
            f.unlink()
            counts["signal_files_deleted"] += 1

    art_path = _artifacts_path(home)
    art = _read_json(art_path)
    if isinstance(art, dict):
        keep = []
        for p in art.get("profiles", []):
            if ids & set(p.get("consent_ids") or []):
                pf = Path(p.get("path", ""))
                if pf.is_file() and pf.resolve() != art_path.resolve():
                    pf.unlink()
                counts["profiles_deleted"] += 1
            else:
                keep.append(p)
        if len(keep) != len(art.get("profiles", [])):
            if keep:
                atomic_write_json(art_path, {"profiles": keep})
            else:
                art_path.unlink(missing_ok=True)

    rp = review_state_path(home)
    state = _read_json(rp) if rp.is_file() else None
    if isinstance(state, dict) and ids & set(state.get("consent_ids") or []):
        rp.unlink()
        counts["review_states_deleted"] += 1
    return counts
