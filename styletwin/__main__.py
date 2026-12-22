"""CLI for the style-twin skeleton: python -m styletwin <command>.

    python -m styletwin sources                 # sources you can opt in (none are on by default)
    python -m styletwin consent                 # show the local consent records
    python -m styletwin opt-in <source> [--scope REF ...]
    python -m styletwin revoke <source>
    python -m styletwin capture                 # read opted-in sources only
    python -m styletwin modulate                # capture + build profile, vector and candidates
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
from .capture import SOURCES, ConsentStore, capture
from .modulator import modulate


def _emit(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m styletwin", description="SkilLab style-twin pipeline (skeleton).")
    ap.add_argument("--home", help="local style-twin state dir (default ~/.skillab/styletwin)")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("sources")
    sub.add_parser("consent")
    p = sub.add_parser("opt-in")
    p.add_argument("source")
    p.add_argument("--scope", nargs="*", default=[])
    p = sub.add_parser("revoke")
    p.add_argument("source")
    sub.add_parser("capture")
    sub.add_parser("modulate")
    sub.add_parser("schema")
    a = ap.parse_args(argv)
    store = ConsentStore(a.home)

    if a.cmd == "sources":
        active = store.active()
        _emit({"sources": [{**asdict(s), "opted_in": s.source_id in active} for s in SOURCES.values()],
               "next_options": ["python -m styletwin opt-in <source>", *next_options("start")]})
    elif a.cmd == "consent":
        _emit({"records": [r.to_dict() for r in store.records()], "stored_at": str(store.path),
               "next_options": ["python -m styletwin capture", "python -m styletwin revoke <source>"]})
    elif a.cmd == "opt-in":
        if a.source not in SOURCES:
            _emit({"error": f"unknown source {a.source}", "known": list(SOURCES)})
            return 2
        rec = store.grant(a.source, a.scope)
        _emit({"granted": rec.to_dict(), "next_options": next_options("capture")})
    elif a.cmd == "revoke":
        ok = store.revoke(a.source)
        _emit({"revoked": ok, "source": a.source, "next_options": ["python -m styletwin consent"]})
    elif a.cmd == "capture":
        _emit(capture(store))
    elif a.cmd == "modulate":
        cap = capture(store)
        res = modulate(cap["signals"])
        res["capture"] = {k: cap[k] for k in ("sources_read", "skipped", "count")}
        _emit(res)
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
