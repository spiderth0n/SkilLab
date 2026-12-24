"""Capture boundary: secret-file refusal and the same redaction the existing audit log uses."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

REDACTED = "[REDACTED]"

# Mirrors skillab_router.auditlog (and the audit-log Sentinel skill) so capture redacts identically
# even when neither is importable.
_SECRET_PATTERNS = [
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)"),
]
_ASSIGNED = re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key|apikey|access[_-]?key)\b(\s*[:=]\s*|\s+is\s+)"
                       r"(['\"]?)([^\s'\",;]{3,})\3")

_SECRET_NAMES = re.compile(r"(?i)^(\.env(\..*)?|.*\.env|credentials?(\..*)?|secrets?(\..*)?|id_rsa.*|id_ed25519.*|"
                           r".*\.(pem|key|p12|pfx|keystore)|.*token.*|.*secret.*)$")


def _audit_redact_text() -> Any | None:
    """Use the audit log's own redact_text when the Router (or the skill script) is importable."""
    mods = ["skillab_router.auditlog"]
    router_src = Path(__file__).resolve().parents[2] / "router" / "src"
    if router_src.is_dir() and str(router_src) not in sys.path:
        sys.path.append(str(router_src))
    for name in mods:
        try:
            import importlib

            mod = importlib.import_module(name)
            if hasattr(mod, "redact_text"):
                return mod.redact_text
        except Exception:  # noqa: BLE001, S112 - fall back to the identical local copy
            continue
    return None


def _local_redact_text(text: str) -> str:
    for pat in _SECRET_PATTERNS:
        text = pat.sub(REDACTED, text)
    return _ASSIGNED.sub(lambda m: f"{m.group(1)}{m.group(2)}{REDACTED}", text)


def redact_text(text: str) -> str:
    fn = _audit_redact_text()
    return fn(text) if fn else _local_redact_text(text)


def _pii_scrubber() -> Any | None:
    """PII Scrubber's class: from the Router, else from the skill script in skills/. There is no copy of its rules here."""
    import importlib
    import importlib.util

    _audit_redact_text()        # puts router/src on the path when it is checked out
    try:
        return importlib.import_module("skillab_router.pii_scrubber").Scrubber
    except ImportError:
        pass
    script = Path(__file__).resolve().parents[2] / "skills/skills/sentinel/security/pii-scrubber/scripts/pii_scrubber.py"
    if not script.is_file():
        return None
    name = "skillab_pii_scrubber_script"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[name] = mod
    return sys.modules[name].Scrubber


def redact_personal(text: str) -> tuple[str, bool]:
    """Secrets out, and personal data (emails, phone numbers, cards) replaced with placeholders. False: PII Scrubber was not
    found, so only secrets were handled."""
    text = redact_text(text)
    scrubber = _pii_scrubber()
    return (scrubber(secrets=False).text(text), True) if scrubber else (text, False)


def is_secret_path(path: Path) -> bool:
    """True for .env files, credential/secret files and key material, which capture never reads."""
    return bool(_SECRET_NAMES.match(path.name)) or any(part == ".env" for part in path.parts)
