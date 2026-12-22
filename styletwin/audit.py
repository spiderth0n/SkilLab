"""Bridge to the EXISTING local audit log (audit-log Sentinel skill / Router auditlog.py).

No new log is created. The bridge looks for a compatible module (the Router's copy) and falls back to the
skill script when a SkilLab-SKILLS checkout is available through SKILLAB_SKILLS_PATH. When neither is
importable, or SKILLAB_AUDIT_LOG=off, recording is a no-op and the pipeline still works.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any

STYLE_TWIN_EVENTS = (
    "style_twin_consent_granted",
    "style_twin_consent_revoked",
    "style_twin_profile_generated",
    "style_twin_reviewed",
    "style_twin_package_requested",
)


def _load() -> Any | None:
    for name in ("skillab_router.auditlog", "audit_log"):
        try:
            return importlib.import_module(name)
        except ImportError:
            continue
    skills = os.environ.get("SKILLAB_SKILLS_PATH")
    if skills:
        script = Path(skills) / "skills" / "sentinel" / "security" / "audit-log" / "scripts"
        if (script / "audit_log.py").is_file():
            sys.path.insert(0, str(script))
            try:
                return importlib.import_module("audit_log")
            except ImportError:
                return None
    return None


def record(event: str, *, outcome: str | None = None, **details: Any) -> dict[str, Any] | None:
    """Append one style-twin event to the existing audit log. Returns the entry, or None if not recorded.

    The audit log redacts secrets itself; callers must still never pass raw captured content.
    """
    mod = _load()
    if mod is None:
        return None
    try:
        return mod.record(event, source="styletwin", outcome=outcome, details=details)
    except Exception:  # noqa: BLE001 - logging must never break the pipeline
        return None
