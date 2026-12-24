"""Tests for real style-twin capture reads: consent boundary, redaction, unreachable sources, end to end.

Uses a local stub HTTP server shaped like the Router API, a locally started Router (when importable),
the hub and test CLIs (when installed) and temporary git repositories. Stdlib + pytest only.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from styletwin.capture import ConsentStore, capture
from styletwin.capture.boundary import is_secret_path, redact_personal, redact_text

FAKE_GH = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1"


@pytest.fixture(autouse=True)
def _audit_off(monkeypatch, tmp_path):
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "off")
    monkeypatch.setenv("SKILLAB_AUDIT_LOG_DIR", str(tmp_path / "audit"))
    monkeypatch.delenv("SKILLAB_STYLETWIN_ROUTER_URL", raising=False)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ------------------------------------------------------------------ stub Router

SESSIONS = {
    "sess-shared": {"id": "sess-shared", "turns": [
        {"request": "Write a Python function parse_csv_rows with type hints. Context: small CLI. "
                    f"Constraints: no new deps. token={FAKE_GH}"},
        {"request": "Now add tests for parse_csv_rows, keep snake_case names."}]},
    "sess-private": {"id": "sess-private", "turns": [{"request": "private conversation never shared"}]},
}
AUDIT = {"entries": [
    {"seq": 7, "event": "routing_decision", "session": "sess-shared",
     "details": {"request": "Refactor the report_builder module, keep it short."}},
]}


class _Stub(BaseHTTPRequestHandler):
    hits: ClassVar[list[str]] = []

    def do_GET(self):
        _Stub.hits.append(self.path)
        if self.path == "/healthz":
            body = {"ok": True}
        elif self.path.startswith("/v1/sessions/"):
            sid = self.path.rsplit("/", 1)[1]
            body = SESSIONS.get(sid, {"id": sid, "turns": [], "pending": None})
        elif self.path.startswith("/v1/audit-log"):
            body = AUDIT
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def stub_router():
    _Stub.hits = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Stub)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


# ------------------------------------------------------------------ consent boundary


def test_real_capture_refuses_without_consent(tmp_path, stub_router):
    res = capture(ConsentStore(tmp_path), router_url=stub_router)
    assert res["status"] == "refused" and res["count"] == 0 and res["mode"] == "real"
    assert _Stub.hits == []  # nothing was contacted


def test_revoked_consent_refuses(tmp_path, stub_router):
    store = ConsentStore(tmp_path)
    store.grant("router-conversations", ["session/sess-shared"])
    store.revoke("router-conversations")
    assert capture(store, router_url=stub_router)["status"] == "refused"
    assert _Stub.hits == []


def test_deny_by_default_empty_scope_reads_nothing(tmp_path, stub_router):
    store = ConsentStore(tmp_path)
    store.grant("router-conversations")  # opted in, but no items listed
    res = capture(store, router_url=stub_router)
    assert res["sources_read"] == [] and res["count"] == 0
    assert any(s["source_id"] == "router-conversations" and "deny by default" in s["reason"] for s in res["skipped"])
    assert _Stub.hits == []


def test_only_listed_items_are_read(tmp_path, stub_router):
    store = ConsentStore(tmp_path)
    store.grant("router-conversations", ["session/sess-shared", "audit/7"])
    res = capture(store, router_url=stub_router)
    assert res["status"] == "ok" and res["sources_read"] == ["router-conversations"]
    refs = {s["provenance"]["item_ref"] for s in res["signals"]}
    assert refs == {"session/sess-shared", "audit/7"}
    assert not any("sess-private" in h for h in _Stub.hits)
    assert all(s["provenance"]["consent_id"] for s in res["signals"])
    assert "private" not in json.dumps(res)


def test_sample_data_only_when_asked(tmp_path):
    store = ConsentStore(tmp_path)
    store.grant("local-git", ["commit/abc1234"])
    real = capture(store)  # real mode: 'commit/abc1234' is not a repo path, so no sample item appears
    assert real["mode"] == "real" and real["count"] == 0
    sample = capture(store, sample=True)
    assert sample["mode"] == "sample" and sample["count"] > 0


# ------------------------------------------------------------------ redaction and secrets


def test_personal_data_needs_pii_scrubber(monkeypatch):
    from styletwin.capture import boundary

    class Scrubber:
        def __init__(self, secrets=True):
            assert secrets is False         # redact_text already did those

        def text(self, text):
            return text.replace("ana@example.com", "[EMAIL_1]")

    said = f"ana@example.com token={FAKE_GH}"
    monkeypatch.setattr(boundary, "_pii_scrubber", lambda: Scrubber)
    assert redact_personal(said) == ("[EMAIL_1] token=[REDACTED]", True)
    monkeypatch.setattr(boundary, "_pii_scrubber", lambda: None)
    assert redact_personal(said) == ("ana@example.com token=[REDACTED]", False)


def test_redacts_like_audit_log(tmp_path, stub_router):
    store = ConsentStore(tmp_path)
    store.grant("router-conversations", ["session/sess-shared"])
    res = capture(store, router_url=stub_router)
    dumped = json.dumps(res)
    assert FAKE_GH not in dumped and "A1b2C3d4" not in dumped
    assert redact_text(f"token={FAKE_GH}") == "token=[REDACTED]"
    assert redact_text("password = hunter2secret") == "password = [REDACTED]"


def test_secret_files_never_read(tmp_path):
    env = tmp_path / ".env"
    env.write_text(f"API_KEY={FAKE_GH}\nclass HiddenThing:\n    pass\n")
    note = tmp_path / "notes.md"
    note.write_text("# Notes\n\ndef build_report(rows):\n    # keep it small\n    return rows\n")
    assert is_secret_path(env) and not is_secret_path(note)
    store = ConsentStore(tmp_path / "home")
    store.grant("supporting-tools", [str(env), str(note)])
    res = capture(store)
    assert {s["provenance"]["item_ref"] for s in res["signals"]} == {str(note)}
    assert [m["item_ref"] for m in res["missing"]] == [str(env)]
    assert FAKE_GH not in json.dumps(res)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env={**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
                               "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}).stdout


def test_local_git_reads_only_named_repo_and_skips_env(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "app.py").write_text("def load_user_data(path):\n    # read rows\n    try:\n        return path\n"
                                 "    except ValueError as exc:\n        raise RuntimeError('bad') from exc\n")
    (repo / ".env").write_text("class SecretClassName:\n    pass\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "Add user data loader")
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q")
    (other / "x.py").write_text("class OtherRepoClass:\n    pass\n")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "Other repo commit")

    store = ConsentStore(tmp_path / "home")
    store.grant("local-git", [str(repo)])
    res = capture(store)
    assert res["sources_read"] == ["local-git"] and res["items_read"] == 1
    refs = {s["provenance"]["item_ref"] for s in res["signals"]}
    assert all(r.startswith(str(repo) + "#") for r in refs)
    kinds = {(s["kind"], s["value"]) for s in res["signals"]}
    assert ("naming", "snake_case") in kinds and ("commit_voice", "imperative") in kinds


# ------------------------------------------------------------------ unreachable sources


def test_unreachable_source_reported_and_others_continue(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.py").write_text("def do_work():\n    return 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "Add work helper")
    dead = f"http://127.0.0.1:{_free_port()}"
    store = ConsentStore(tmp_path / "home")
    store.grant("router-conversations", ["session/sess-shared"])
    store.grant("local-git", [str(repo)])
    res = capture(store, router_url=dead)
    assert res["status"] == "partial"
    assert [u["source_id"] for u in res["unavailable"]] == ["router-conversations"]
    assert "unreachable" in res["unavailable"][0]["reason"]
    assert res["sources_read"] == ["local-git"] and res["count"] > 0


def test_missing_item_reported(tmp_path, stub_router):
    store = ConsentStore(tmp_path)
    store.grant("router-conversations", ["session/does-not-exist"])
    res = capture(store, router_url=stub_router)
    assert res["count"] == 0 and res["missing"][0]["item_ref"] == "session/does-not-exist"


# ------------------------------------------------------------------ CLI


def _cli(*args: str) -> tuple[int, dict]:
    proc = subprocess.run([sys.executable, "-m", "styletwin", *args], cwd=ROOT, check=False, capture_output=True, text=True)
    return proc.returncode, json.loads(proc.stdout)


def test_cli_sources_and_consent_file(tmp_path, stub_router):
    home = tmp_path / "home"
    code, out = _cli("--home", str(home), "capture", "sources")
    assert code == 0 and {s["source_id"] for s in out["sources"]} == {
        "router-conversations", "hub-skills", "test-runs", "local-git", "supporting-tools"}
    code, out = _cli("--home", str(home), "capture")
    assert code == 3 and out["status"] == "refused"
    cfile = tmp_path / "shared-consent.json"
    ConsentStore(path=cfile).grant("router-conversations", ["session/sess-shared"])
    code, out = _cli("--home", str(home), "capture", "--consent", str(cfile), "--router-url", stub_router)
    assert code == 0 and out["sources_read"] == ["router-conversations"] and out["count"] > 0
    code, out = _cli("--home", str(home), "capture", "--consent", str(tmp_path / "nope.json"))
    assert code == 2 and out["status"] == "refused"


# ------------------------------------------------------------------ hub and test CLIs


def _bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for cand in (Path("/workspace/SkilLab-hub/.venv/bin") / name, Path("/workspace/SkilLab-test/.venv/bin") / name,
                 Path("/workspace/SkilLab-Router/.venv/bin") / name):
        if cand.is_file():
            return str(cand)
    return None


@pytest.mark.skipif(not _bin("skillab-hub"), reason="skillab-hub CLI not installed")
def test_hub_cli_skill_and_draft(tmp_path, monkeypatch):
    hub = _bin("skillab-hub")
    monkeypatch.setenv("SKILLAB_HUB_BIN", hub)
    lib = tmp_path / "lib"
    skill = tmp_path / "csv_stats"
    skill.mkdir()
    (skill / "SKILL.md").write_text("---\nname: csv-stats\ndescription: Summarize CSV files with row counts and means.\n"
                                    "---\n# CSV stats\n\n1. Run scripts/stats.py.\n2. Report row_count first.\n")
    subprocess.run([hub, "--home", str(lib), "--json", "add", str(skill)], check=True, capture_output=True)
    monkeypatch.setenv("SKILLAB_STYLETWIN_HUB_HOME", str(lib))
    draft = tmp_path / "drafts" / "my-style"
    draft.mkdir(parents=True)
    (draft / "SKILL.md").write_text("---\nname: my-style\n---\nclass StyleDraft:\n    pass\n")
    store = ConsentStore(tmp_path / "home")
    store.grant("hub-skills", ["skill/csv-stats", f"draft:{draft}"])
    res = capture(store)
    assert res["sources_read"] == ["hub-skills"] and res["items_read"] == 2
    assert {s["provenance"]["item_ref"] for s in res["signals"]} == {"skill/csv-stats", f"draft:{draft}"}


@pytest.mark.skipif(not _bin("skillab-test"), reason="skillab-test CLI not installed")
def test_test_cli_runs(tmp_path, monkeypatch):
    tb = _bin("skillab-test")
    monkeypatch.setenv("SKILLAB_TEST_BIN", tb)
    runs = tmp_path / "runs-home"
    example = ROOT / "test" / "examples" / "csv-stats"
    if not example.is_dir():
        pytest.skip("test submodule not checked out")
    subprocess.run([tb, "--home", str(runs), "test", str(example), "--json"], check=True, capture_output=True)
    listing = json.loads(subprocess.run([tb, "--home", str(runs), "results", "--json"], check=True,
                                        capture_output=True, text=True).stdout)
    run_id = listing["data"]["runs"][0]["run_id"]
    monkeypatch.setenv("SKILLAB_STYLETWIN_TEST_HOME", str(runs))
    store = ConsentStore(tmp_path / "home")
    store.grant("test-runs", [f"run/{run_id}", "run/not-there"])
    res = capture(store)
    assert res["sources_read"] == ["test-runs"] and res["items_read"] == 1
    assert any(s["kind"] == "test_style" for s in res["signals"])
    assert res["missing"][0]["item_ref"] == "run/not-there"


# ------------------------------------------------------------------ end to end against a locally started Router


def _router_python() -> str | None:
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401

        return sys.executable
    except ImportError:
        cand = Path("/workspace/SkilLab-Router/.venv/bin/python")
        return str(cand) if cand.is_file() else None


@pytest.mark.skipif(not (ROOT / "router" / "src").is_dir() or not _router_python(),
                    reason="Router submodule or its dependencies not available")
def test_end_to_end_against_local_router(tmp_path, monkeypatch):
    py = _router_python()
    monkeypatch.setenv("SKILLAB_AUDIT_LOG", "on")
    monkeypatch.setenv("SKILLAB_AUDIT_LOG_DIR", str(tmp_path / "router-audit"))
    port = _free_port()
    env = {**os.environ, "PYTHONPATH": str(ROOT / "router" / "src"), "SKILLAB_ROUTER_PROVIDER": "fake",
           "SKILLAB_ROUTER_PERSIST": "1", "SKILLAB_ROUTER_HOME": str(tmp_path / "router-home"),
           "SKILLAB_AUDIT_LOG": "on", "SKILLAB_AUDIT_LOG_DIR": str(tmp_path / "router-audit")}
    env.pop("SKILLAB_ROUTER_TOKEN", None)
    proc = subprocess.Popen([py, "-m", "uvicorn", "skillab_router.api:create_app", "--factory", "--host",
                             "127.0.0.1", "--port", str(port)], env=env, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(f"{base}/healthz", timeout=1).read()
                break
            except OSError:
                time.sleep(0.2)
        else:
            pytest.fail("local Router did not start")
        req = urllib.request.Request(f"{base}/v1/route", method="POST", headers={"Content-Type": "application/json"},
                                     data=json.dumps({"request": "Write a Python function to parse a CSV file. "
                                                                 "Use snake_case and type hints. Context: small CLI.",
                                                      "session_id": "shared-chat"}).encode())
        urllib.request.urlopen(req, timeout=30).read()

        store = ConsentStore(tmp_path / "home")
        store.grant("router-conversations", ["session/shared-chat", "audit/session/shared-chat"])
        res = capture(store, ["router-conversations"], router_url=base)
        assert res["status"] == "ok", res
        assert res["sources_read"] == ["router-conversations"] and res["items_read"] == 2
        kinds = {(s["kind"], s["value"]) for s in res["signals"]}
        assert ("prompting", "structured-with-constraints") in kinds
        assert ("naming", "snake_case") in kinds

        # the capture is logged in the existing audit log (Router's copy)
        log = tmp_path / "router-audit" / "audit.jsonl"
        assert log.is_file()
        rows = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
        caps = [r for r in rows if (r.get("details") or {}).get("step") == "capture"]
        assert caps and caps[-1]["details"]["items_read"] == 2
        assert "snake_case" not in json.dumps(caps)  # ids and counts only
    finally:
        proc.terminate()
        proc.wait(timeout=10)
