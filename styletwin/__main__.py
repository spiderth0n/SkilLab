"""CLI for the style-twin pipeline: python -m styletwin <command>.

    python -m styletwin sources [--check]       # sources you can opt in, how to name their items, reachability
    python -m styletwin capture sources [--check]
    python -m styletwin consent                 # show the local consent records
    python -m styletwin opt-in <source> --scope ITEM [ITEM ...]
    python -m styletwin revoke <source>
    python -m styletwin capture [--consent FILE] [--source ID ...] [--router-url URL] [--sample]
    python -m styletwin modulate [--consent FILE] [--sample] [--out profile.json]
    python -m styletwin schema                  # print the JSON Schema paths
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import next_options
from .capture import SOURCES, ConsentStore, capture, get_adapter
from .modulator import modulate


def _emit(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _list_sources(store: ConsentStore, check: bool) -> None:
    active = store.active()
    rows = []
    for s in SOURCES.values():
        row: dict[str, Any] = {**asdict(s), "opted_in": s.source_id in active,
                               "shared_items": list(active[s.source_id].scope) if s.source_id in active else []}
        if check:
            row.update({k: v for k, v in get_adapter(s.source_id).describe().items() if k in ("status", "detail")})
        rows.append(row)
    _emit({"sources": rows, "consent_file": str(store.path),
           "note": "Nothing is read unless an active consent record lists the source and its items.",
           "next_options": ["python -m styletwin opt-in <source> --scope <item> ...",
                            "python -m styletwin capture --consent <file>", *next_options("start")]})


def _add_capture_opts(p: argparse.ArgumentParser) -> None:
    p.add_argument("--consent", help="consent file to use (default <home>/consent.json)")
    p.add_argument("--source", action="append", dest="sources", help="limit to this source id (repeatable)")
    p.add_argument("--router-url", help="Router HTTP base URL (default $SKILLAB_STYLETWIN_ROUTER_URL or "
                                        "http://127.0.0.1:8788)")
    p.add_argument("--sample", action="store_true", help="use the skeleton's sample data instead of real sources")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m styletwin", description="SkilLab style-twin pipeline.")
    ap.add_argument("--home", help="local style-twin state dir (default ~/.skillab/styletwin)")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("sources", help="list sources you can opt in")
    p.add_argument("--check", action="store_true", help="also check whether each real source is reachable")
    sub.add_parser("consent")
    p = sub.add_parser("opt-in")
    p.add_argument("source")
    p.add_argument("--scope", nargs="*", default=[], help="items to share (ids or paths); real capture reads only these")
    p = sub.add_parser("revoke")
    p.add_argument("source")
    p = sub.add_parser("capture", help="read opted-in, explicitly listed items from real sources")
    p.add_argument("what", nargs="?", choices=["sources"], help="'sources' lists the available sources")
    p.add_argument("--check", action="store_true", help="with 'sources': check reachability")
    _add_capture_opts(p)
    p = sub.add_parser("modulate")
    _add_capture_opts(p)
    p.add_argument("--out", help="also write the modulator output to this JSON file, ready for the Router "
                                 "dashboard (skillab-router style-twin load --profile FILE)")
    sub.add_parser("schema")
    a = ap.parse_args(argv)
    consent_file = getattr(a, "consent", None)
    store = ConsentStore(a.home, path=consent_file)
    if consent_file and not Path(consent_file).expanduser().is_file():
        _emit({"status": "refused", "reason": f"consent file not found: {consent_file}", "count": 0})
        return 2

    if a.cmd == "sources" or (a.cmd == "capture" and a.what == "sources"):
        _list_sources(store, a.check)
    elif a.cmd == "consent":
        _emit({"records": [r.to_dict() for r in store.records()], "stored_at": str(store.path),
               "next_options": ["python -m styletwin capture", "python -m styletwin revoke <source>"]})
    elif a.cmd == "opt-in":
        if a.source not in SOURCES:
            _emit({"error": f"unknown source {a.source}", "known": list(SOURCES)})
            return 2
        rec = store.grant(a.source, a.scope)
        out: dict[str, Any] = {"granted": rec.to_dict(), "next_options": next_options("capture")}
        if not rec.scope:
            out["note"] = "No items listed: real capture denies this source by default. Re-run with --scope <item>."
        _emit(out)
    elif a.cmd == "revoke":
        store.last_purge = None
        ok = store.revoke(a.source)
        _emit({"revoked": ok, "source": a.source, "deleted": store.last_purge,
               "note": "Signals cached under this source's consent, saved profiles built from them and the "
                       "Router review state loaded from them are deleted.",
               "next_options": ["python -m styletwin consent"]})
    elif a.cmd in ("capture", "modulate"):
        cap = capture(store, a.sources, sample=a.sample, router_url=a.router_url)
        if a.cmd == "modulate":
            res = modulate(cap["signals"])
            res["capture"] = {k: cap[k] for k in ("status", "mode", "sources_read", "skipped", "unavailable", "count")}
            if a.out and cap["status"] != "refused":
                from .capture.store import atomic_write_json, register_profile

                out_path = Path(a.out).expanduser()
                atomic_write_json(out_path, res)
                register_profile(store.home, out_path, res["style_profile"]["profile_id"], res["consent_ids"])
                res["written_to"] = str(out_path)
                res["next_options"] = [f"skillab-router style-twin load --profile {out_path}",
                                      "POST /v1/style-twin/profile with this file's JSON", *res["next_options"]]
            elif a.out:
                res["written_to"] = None
            _emit(res)
        else:
            _emit(cap)
        return 3 if cap["status"] == "refused" else 0
    elif a.cmd == "schema":
        docs = Path(__file__).resolve().parents[1] / "docs" / "style-twin" / "schemas"
        _emit({"schemas": sorted(p.name for p in docs.glob("*.json")), "next_options": next_options("modulate")})
    else:
        ap.print_help()
        print("\nNext options:")
        for i, o in enumerate(next_options("start"), 1):
            print(f"  {i}. {o}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
