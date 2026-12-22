"""Style-twin blockers from the root side: modulate --out, cached signals, deletion on consent revoke."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from styletwin.__main__ import main
from styletwin.capture import ConsentStore, capture
from styletwin.capture.store import review_state_path


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "off")
    monkeypatch.setenv("SKILLAB_AUDIT_LOG_DIR", str(tmp_path / "audit"))
    monkeypatch.setenv("SKILLAB_STYLETWIN_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("SKILLAB_STYLETWIN_STATE", raising=False)


def _capture(tmp_path):
    store = ConsentStore(tmp_path / "home")
    rec = store.grant("local-git", scope=[str(ROOT)])
    res = capture(store, ["local-git"])
    return store, rec, res


def test_capture_caches_signals_per_consent(tmp_path):
    _store, rec, res = _capture(tmp_path)
    assert res["status"] == "ok" and res["count"] > 0
    cached = tmp_path / "home" / "signals" / (rec.consent_id + ".json")
    assert cached.is_file()
    data = json.loads(cached.read_text())
    assert data["consent_id"] == rec.consent_id and data["count"] == res["count"]
    assert res["consent_ids"] == [rec.consent_id]


def test_modulate_out_writes_router_ready_profile(tmp_path, capsys):
    out = tmp_path / "profile.json"
    store = ConsentStore(tmp_path / "home")
    rec = store.grant("local-git", scope=[str(ROOT)])
    assert main(["--home", str(tmp_path / "home"), "modulate", "--out", str(out)]) == 0
    capsys.readouterr()
    data = json.loads(out.read_text())
    assert {"style_profile", "proficiency_vector", "candidates"} <= set(data)
    assert data["consent_ids"] == [rec.consent_id]
    art = json.loads((tmp_path / "home" / "artifacts.json").read_text())
    assert art["profiles"][0]["path"] == str(out.resolve())


def test_revoke_deletes_signals_profile_and_router_state(tmp_path, capsys):
    out = tmp_path / "profile.json"
    store = ConsentStore(tmp_path / "home")
    rec = store.grant("local-git", scope=[str(ROOT)])
    main(["--home", str(tmp_path / "home"), "modulate", "--out", str(out)])
    capsys.readouterr()
    state = review_state_path(tmp_path / "home")
    state.write_text(json.dumps({"profile_source": "loaded", "consent_ids": [rec.consent_id]}))
    other = tmp_path / "home" / "signals" / "ffffffffffff.json"
    other.write_text(json.dumps({"consent_id": "ffffffffffff", "signals": [], "count": 0}))

    assert main(["--home", str(tmp_path / "home"), "revoke", "local-git"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["revoked"] is True
    assert res["deleted"] == {"signals_deleted": res["deleted"]["signals_deleted"], "signal_files_deleted": 1,
                              "profiles_deleted": 1, "review_states_deleted": 1}
    assert res["deleted"]["signals_deleted"] > 0
    assert not (tmp_path / "home" / "signals" / (rec.consent_id + ".json")).exists()
    assert not out.exists() and not state.exists()
    assert other.exists()   # another consent's cache is untouched


def test_revoke_keeps_router_state_from_another_consent(tmp_path):
    store, _rec, _ = _capture(tmp_path)
    state = review_state_path(tmp_path / "home")
    state.write_text(json.dumps({"profile_source": "loaded", "consent_ids": ["someone-else"]}))
    store.revoke("local-git")
    assert state.exists()
    assert store.last_purge["review_states_deleted"] == 0


def test_purge_is_audited_with_counts_only(tmp_path, monkeypatch):
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "on")
    store, _rec, res = _capture(tmp_path)
    store.revoke("local-git")
    log = tmp_path / "audit" / "audit.jsonl"
    rows = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    purges = [r for r in rows if (r.get("details") or {}).get("step") == "purge"]
    assert purges and purges[-1]["details"]["signal_files_deleted"] == 1
    values = {s["value"] for s in res["signals"]}
    assert not any(v in json.dumps(purges) for v in values if len(v) > 6)
