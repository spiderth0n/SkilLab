"""Capture run: read only opted-in sources and return typed signals with provenance."""

from __future__ import annotations

import datetime as _dt
from typing import Any

from .consent import ConsentStore
from .extract import extract
from .signals import Provenance, StyleSignal
from .sources import SOURCES, get_adapter


def capture(store: ConsentStore, source_ids: list[str] | None = None) -> dict[str, Any]:
    """Capture signals from opted-in sources only.

    Sources without active consent are skipped and reported. With no consent at all, nothing is read.
    """
    active = store.active()
    wanted = source_ids or list(SOURCES)
    signals: list[StyleSignal] = []
    skipped: list[dict[str, str]] = []
    read: list[str] = []
    now = _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    for sid in wanted:
        consent = active.get(sid)
        if consent is None:
            skipped.append({"source_id": sid, "reason": "not opted in"})
            continue
        if sid not in SOURCES:
            skipped.append({"source_id": sid, "reason": "unknown source"})
            continue
        adapter = get_adapter(sid)
        for ref in adapter.list_items():
            if not consent.covers(ref):
                continue
            prov = Provenance(source_id=sid, item_ref=ref, consent_id=consent.consent_id, captured_at=now)
            signals.extend(extract(adapter.read(ref), prov))
        read.append(sid)
    from .. import next_options

    return {"status": "skeleton", "sources_read": read, "skipped": skipped,
            "signals": [s.to_dict() for s in signals], "count": len(signals),
            "next_options": next_options("capture")}
