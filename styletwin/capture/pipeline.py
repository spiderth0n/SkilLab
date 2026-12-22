"""Capture run: read only what an active consent record lists, from real sources, and return typed signals."""

from __future__ import annotations

import datetime as _dt
from typing import Any

from .consent import ConsentStore
from .extract import extract
from .signals import Provenance, StyleSignal
from .sources import SOURCES, ItemNotFound, SourceError, SourceUnavailable, get_adapter

CAPTURE_EVENT = "style_twin_profile_generated"  # existing style-twin event; details.step marks it as a capture


def capture(store: ConsentStore, source_ids: list[str] | None = None, *, sample: bool = False,
            router_url: str | None = None) -> dict[str, Any]:
    """Capture signals from opted-in sources only.

    Real mode (default):
    - refuses to run (status "refused") unless at least one consent record is active;
    - deny by default: a source is read only if its active consent lists items in its scope, and only
      those listed items are read;
    - an unreachable source is reported in "unavailable" and the other sources are still read;
      sample data is never substituted.

    Sample mode (sample=True, CLI --sample): the skeleton's sample data, with the old scope rule
    (empty scope = all sample items of that source).
    """
    from .. import next_options
    from ..audit import record

    active = store.active()
    wanted = source_ids or list(SOURCES)
    signals: list[StyleSignal] = []
    skipped: list[dict[str, str]] = []
    unavailable: list[dict[str, str]] = []
    missing: list[dict[str, str]] = []
    read: list[str] = []
    items_read = 0
    now = _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    mode = "sample" if sample else "real"

    if not active:
        record(CAPTURE_EVENT, outcome="refused", step="capture", mode=mode, reason="no active consent")
        return {"status": "refused", "mode": mode, "reason": "no active consent record: capture reads nothing",
                "sources_read": [], "skipped": [{"source_id": s, "reason": "not opted in"} for s in wanted],
                "unavailable": [], "missing": [], "signals": [], "count": 0,
                "next_options": [("opt in a source and list the items to share: "
                                  "python -m styletwin opt-in <source> --scope <item> ..."),
                                 *next_options("start")]}

    for sid in wanted:
        consent = active.get(sid)
        if consent is None:
            skipped.append({"source_id": sid, "reason": "not opted in"})
            continue
        if sid not in SOURCES:
            skipped.append({"source_id": sid, "reason": "unknown source"})
            continue
        if not sample and not consent.scope:
            skipped.append({"source_id": sid, "reason": "opted in but no items listed (deny by default)"})
            continue
        try:
            adapter = get_adapter(sid, sample=sample, **({"base_url": router_url} if router_url and
                                                          sid == "router-conversations" else {}))
            adapter.check()
        except SourceUnavailable as exc:
            unavailable.append({"source_id": sid, "reason": str(exc)})
            continue
        except SourceError as exc:
            unavailable.append({"source_id": sid, "reason": str(exc)})
            continue

        if sample:
            refs = [r for r in adapter.list_items() if consent.covers(r, sample=True)]
        else:
            refs = []
            for entry in consent.scope:
                try:
                    refs.extend(adapter.expand(entry))
                except SourceUnavailable as exc:
                    unavailable.append({"source_id": sid, "reason": str(exc)})
                except SourceError as exc:
                    missing.append({"source_id": sid, "item_ref": entry, "reason": str(exc)})
        source_ok = True
        for ref in dict.fromkeys(refs):
            try:
                item = adapter.read(ref)
            except SourceUnavailable as exc:
                unavailable.append({"source_id": sid, "reason": str(exc)})
                source_ok = False
                break
            except (ItemNotFound, SourceError, OSError) as exc:
                missing.append({"source_id": sid, "item_ref": ref, "reason": str(exc)})
                continue
            items_read += 1
            prov = Provenance(source_id=sid, item_ref=ref, consent_id=consent.consent_id, captured_at=now)
            found = extract(item, prov)
            if item.kind == "code" and item.meta.get("commit_message"):
                from .sources import SourceItem

                found += [s for s in extract(SourceItem(ref, "commits", item.meta["commit_message"]), prov)
                          if s.kind == "commit_voice"]
            signals.extend(found)
        if source_ok:
            read.append(sid)

    from .store import consent_ids_of, store_signals

    consent_ids = sorted({active[sid].consent_id for sid in read})
    cached = store_signals(store.home, [s.to_dict() for s in signals], consent_ids) if consent_ids else 0
    status = "ok" if not unavailable else ("partial" if read else "unavailable")
    record(CAPTURE_EVENT, outcome=status, step="capture", mode=mode, sources_read=len(read),
           items_read=items_read, signals=len(signals), skipped=len(skipped), unavailable=len(unavailable),
           missing=len(missing))
    return {"status": status, "mode": mode, "sources_read": read, "items_read": items_read, "skipped": skipped,
            "unavailable": unavailable, "missing": missing,
            "signals": [s.to_dict() for s in signals], "count": len(signals),
            "consent_ids": consent_ids_of([s.to_dict() for s in signals]), "cached_signal_files": cached,
            "next_options": next_options("capture")}
