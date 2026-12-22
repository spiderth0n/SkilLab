"""Source adapters for the existing MCP/HTTP/CLI doors.

Real adapters read ONLY through public surfaces that already exist:

- router-conversations: Router HTTP API, GET /v1/sessions/{id} (shared sessions) and
  GET /v1/audit-log (routing decisions, which keep the request text). Base URL from
  $SKILLAB_STYLETWIN_ROUTER_URL or http://127.0.0.1:8788.
- hub-skills: hub CLI "skillab-hub --json list" / "show <name>" (library skills), or a local
  style-twin draft folder ("draft:<dir>") written by "skillab-hub style-twin-draft".
- test-runs: SkilLab-test CLI "skillab-test results --json" / "show <run> --json".
- local-git: git log / git show of local repository paths named in the consent record.
- supporting-tools: selected outputs of the SupTools (for example Notewell notes), by file path.

Stdlib only (urllib + local subprocess calls, no shell). No tokens: if a Router needs
SKILLAB_ROUTER_TOKEN it is reported as unreachable. Sample data lives only in SampleAdapter,
used with --sample and in tests.

Adapters never decide what may be read: the pipeline passes only items the consent record lists.
Every adapter refuses secret-looking or .env files and redacts text the way the audit log does.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Protocol

from .boundary import is_secret_path, redact_text

TIMEOUT = 10.0
MAX_TEXT = 20000
MAX_COMMITS = 20
DEFAULT_ROUTER_URL = "http://127.0.0.1:8788"


class SourceError(Exception):
    """Base class for adapter problems."""


class SourceUnavailable(SourceError):
    """The source could not be reached (not running, CLI missing, bad response)."""


class ItemNotFound(SourceError):
    """The source answered, but the listed item does not exist (or may not be read)."""


@dataclass
class SourceItem:
    """One readable item in a source: a shared conversation, a commit, a file or a test run."""

    ref: str
    kind: str            # conversation | code | commits | tests
    text: str = ""       # content read from the source; held in memory only, never stored verbatim
    meta: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SourceInfo:
    source_id: str
    title: str
    via: str             # http | cli | local
    endpoint: str        # which existing door it uses
    item_kind: str
    item_refs: str = ""  # how consent scope entries name items in this source


SOURCES: dict[str, SourceInfo] = {
    "router-conversations": SourceInfo(
        "router-conversations", "Shared Router conversations and sessions", "http",
        "Router HTTP GET /v1/sessions/{id} and GET /v1/audit-log", "conversation",
        "session/<session-id>, audit/<seq> or audit/session/<session-id>"),
    "hub-skills": SourceInfo(
        "hub-skills", "Skills you added to the hub library, and local style-twin drafts", "cli",
        "hub CLI: skillab-hub --json list | show <name> (same data as MCP list_skills / get_skill)", "code",
        "skill/<name>[@version] or draft:<draft-dir>"),
    "test-runs": SourceInfo(
        "test-runs", "Your past SkilLab-test runs and cases", "cli",
        "SkilLab-test CLI: skillab-test results --json | show <run> --json (same data as MCP list_results / get_result)",
        "tests", "run/<run-id>"),
    "local-git": SourceInfo(
        "local-git", "Selected local repositories and commit history", "local",
        "local git log / git show (read-only), only for repository paths the consent names", "commits",
        "<repo-path> (its recent commits) or <repo-path>#<commit>"),
    "supporting-tools": SourceInfo(
        "supporting-tools", "Selected past work from supporting tools (SupTools, e.g. Notewell notes)", "local",
        "selected SupTools output files (Markdown/text/code) by path", "code",
        "<file-path> or notewell:<vault-root>#<note-name>"),
}


# ------------------------------------------------------------------ helpers


def _clip(text: str) -> str:
    return redact_text(text[:MAX_TEXT])


def _which(name: str, env: str) -> str:
    override = os.environ.get(env)
    if override:
        if Path(override).is_file():
            return override
        raise SourceUnavailable(f"{env}={override} is not a file")
    found = shutil.which(name)
    if not found:
        raise SourceUnavailable(f"{name} CLI not found on PATH (set {env} to its path)")
    return found


def _run(cmd: list[str], cwd: str | Path | None = None) -> str:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                              timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SourceUnavailable(f"{Path(cmd[0]).name} failed to run: {exc.__class__.__name__}") from exc
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip().splitlines()
        raise ItemNotFound(f"{Path(cmd[0]).name} exited {proc.returncode}: {msg[-1][:200] if msg else ''}")
    return proc.stdout


def _run_json(cmd: list[str]) -> Any:
    out = _run(cmd)
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise SourceUnavailable(f"{Path(cmd[0]).name} did not return JSON") from exc


def _http_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ItemNotFound(f"not found (HTTP 404) at {url}") from exc
        if exc.code in (401, 403):
            raise SourceUnavailable(f"Router requires authentication (HTTP {exc.code}); capture uses no tokens") from exc
        raise SourceUnavailable(f"HTTP {exc.code} from {url}") from exc
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise SourceUnavailable(f"unreachable: {url} ({reason})") from exc
    except json.JSONDecodeError as exc:
        raise SourceUnavailable(f"non-JSON response from {url}") from exc


def _read_text_file(path: Path) -> str:
    if is_secret_path(path):
        raise ItemNotFound(f"refused: {path.name} looks like a secrets or .env file")
    if not path.is_file():
        raise ItemNotFound(f"no such file: {path}")
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise ItemNotFound(f"cannot read {path}: {exc.__class__.__name__}") from exc


# ------------------------------------------------------------------ adapters


class SourceAdapter(Protocol):
    info: SourceInfo

    def check(self) -> None: ...

    def expand(self, scope_entry: str) -> list[str]: ...

    def read(self, item_ref: str) -> SourceItem: ...

    def list_items(self) -> list[str]: ...


class BaseAdapter:
    sample = False

    def __init__(self, info: SourceInfo):
        self.info = info

    def check(self) -> None:
        return None

    def expand(self, scope_entry: str) -> list[str]:
        return [scope_entry]

    def list_items(self) -> list[str]:
        """Real adapters do not enumerate: only items named in the consent are known."""
        return []

    def describe(self) -> dict[str, Any]:
        try:
            self.check()
            status, detail = "reachable", ""
        except SourceError as exc:
            status, detail = "unreachable", str(exc)
        return {**asdict(self.info), "status": status, "detail": detail}


class RouterAdapter(BaseAdapter):
    """Shared Router sessions and audit-log routing decisions, via the Router HTTP API."""

    def __init__(self, info: SourceInfo, base_url: str | None = None):
        super().__init__(info)
        self.base = (base_url or os.environ.get("SKILLAB_STYLETWIN_ROUTER_URL") or DEFAULT_ROUTER_URL).rstrip("/")
        if urllib.parse.urlparse(self.base).scheme not in ("http", "https"):
            raise SourceUnavailable(f"router URL must be http(s): {self.base}")

    def check(self) -> None:
        data = _http_json(f"{self.base}/healthz")
        if not isinstance(data, dict) or not data.get("ok"):
            raise SourceUnavailable(f"unexpected /healthz response from {self.base}")

    def read(self, item_ref: str) -> SourceItem:
        if item_ref.startswith("audit/"):
            return self._read_audit(item_ref)
        sid = item_ref.removeprefix("session/")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", sid):
            raise ItemNotFound(f"invalid session id {sid!r}")
        data = _http_json(f"{self.base}/v1/sessions/{urllib.parse.quote(sid, safe='')}")
        turns = (data.get("turns") or []) if isinstance(data, dict) else []
        if not turns:
            raise ItemNotFound(f"session {sid!r} has no turns (unknown session, or sessions are not persisted)")
        text = "\n".join(str(t.get("request", "")) for t in turns if isinstance(t, dict))
        return SourceItem(f"session/{sid}", "conversation", _clip(text), {"turns": str(len(turns))})

    def _read_audit(self, item_ref: str) -> SourceItem:
        data = _http_json(f"{self.base}/v1/audit-log?limit=1000")
        rows = data.get("entries", []) if isinstance(data, dict) else []
        key = item_ref[len("audit/"):]
        if key.startswith("session/"):
            sid = key[len("session/"):]
            hits = [r for r in rows if r.get("session") == sid and r.get("event") == "routing_decision"]
        else:
            hits = [r for r in rows if str(r.get("seq")) == key]
        if not hits:
            raise ItemNotFound(f"no audit-log entry matches {item_ref!r}")
        text = "\n".join(str((r.get("details") or {}).get("request", "")) for r in hits)
        return SourceItem(item_ref, "conversation", _clip(text), {"entries": str(len(hits))})


class HubAdapter(BaseAdapter):
    """Hub library skills through the hub CLI, plus local style-twin draft folders."""

    def __init__(self, info: SourceInfo, home: str | None = None):
        super().__init__(info)
        self.home = home or os.environ.get("SKILLAB_STYLETWIN_HUB_HOME")

    def _cli(self) -> list[str]:
        cmd = [_which("skillab-hub", "SKILLAB_HUB_BIN"), "--json"]
        if self.home:
            cmd += ["--home", self.home]
        return cmd

    def check(self) -> None:
        self._cli()

    def read(self, item_ref: str) -> SourceItem:
        if item_ref.startswith("draft:"):
            d = Path(item_ref[len("draft:"):]).expanduser()
            md = d / "SKILL.md" if d.is_dir() else d
            return SourceItem(item_ref, "code", _clip(_read_text_file(md)), {"draft": d.name})
        spec = item_ref.removeprefix("skill/")
        if spec.startswith("-"):
            raise ItemNotFound(f"invalid skill ref {item_ref!r}")
        data = _run_json([*self._cli(), "show", spec])
        skill = data.get("skill", {}) if isinstance(data, dict) else {}
        parts = [str(skill.get("description", "")), str(skill.get("body", ""))]
        return SourceItem(f"skill/{spec}", "code", _clip("\n".join(parts)),
                          {"files": str(len(skill.get("files") or []))})


class TestAdapter(BaseAdapter):
    """Saved SkilLab-test runs through the test CLI."""

    def __init__(self, info: SourceInfo, home: str | None = None):
        super().__init__(info)
        self.home = home or os.environ.get("SKILLAB_STYLETWIN_TEST_HOME")

    def _cli(self) -> list[str]:
        cmd = [_which("skillab-test", "SKILLAB_TEST_BIN")]
        if self.home:
            cmd += ["--home", self.home]
        return cmd

    def check(self) -> None:
        self._cli()

    def read(self, item_ref: str) -> SourceItem:
        run = item_ref.removeprefix("run/")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", run) or run.startswith("."):
            raise ItemNotFound(f"invalid run id {run!r}")
        env = _run_json([*self._cli(), "show", run, "--json"])
        if not isinstance(env, dict) or not env.get("ok"):
            raise ItemNotFound(f"run {run!r} not found")
        data = env.get("data") or {}
        lines = [f"run {run} skill {data.get('skill', '')}"]
        for e in data.get("entries") or []:
            if isinstance(e, dict):
                cid = str(e.get("id", "")).replace("-", "_")
                lines.append(f"def test_{cid}():  # {e.get('kind', '')}\n"
                             f"    # prompt: {e.get('prompt', '')}\n    assert {e.get('status') == 'pass'}")
        return SourceItem(f"run/{run}", "tests", _clip("\n".join(lines)),
                          {"cases": str(len(data.get("entries") or []))})


class GitAdapter(BaseAdapter):
    """Commit messages and diffs of local repositories the consent record names."""

    @staticmethod
    def _split(ref: str) -> tuple[Path, str | None]:
        repo, _, commit = ref.partition("#")
        return Path(repo).expanduser(), (commit or None)

    def expand(self, scope_entry: str) -> list[str]:
        repo, commit = self._split(scope_entry)
        if commit:
            return [scope_entry]
        if not (repo / ".git").exists():
            raise ItemNotFound(f"not a git repository: {repo}")
        out = _run(["git", "-C", str(repo), "log", f"-n{MAX_COMMITS}", "--no-merges", "--format=%h"])
        return [f"{scope_entry}#{h}" for h in out.split()]

    def read(self, item_ref: str) -> SourceItem:
        repo, commit = self._split(item_ref)
        if not commit or not re.fullmatch(r"[0-9a-fA-F]{4,40}", commit):
            raise ItemNotFound(f"invalid commit ref {item_ref!r}")
        if not (repo / ".git").exists():
            raise ItemNotFound(f"not a git repository: {repo}")
        msg = _run(["git", "-C", str(repo), "show", "-s", "--format=%B", commit])
        names = _run(["git", "-C", str(repo), "show", "--format=", "--name-only", "-z", commit]).split("\0")
        names = [n.strip("\n") for n in names if n.strip("\n")]
        safe = [n for n in names if not is_secret_path(Path(n))]
        diff = ""
        if safe:
            diff = _run(["git", "-C", str(repo), "show", "--format=", "--unified=0", commit, "--", *safe])
        added = "\n".join(line[1:] for line in diff.splitlines()
                         if line.startswith("+") and not line.startswith("+++"))
        kind = "code" if added.strip() else "commits"
        text = msg.strip() + ("\n" + added if added.strip() else "")
        return SourceItem(item_ref, kind, _clip(text), {"commit_message": redact_text(msg.strip()[:200]),
                                                      "files": str(len(safe)),
                                                      "skipped_secret_files": str(len(names) - len(safe))})


class SupportingToolsAdapter(BaseAdapter):
    """Selected SupTools outputs (e.g. Notewell notes), by the file path the consent names."""

    TEXT_SUFFIXES: ClassVar[set[str]] = {".md", ".txt", ".py", ".js", ".ts", ".yaml", ".yml", ".toml", ".json", ".html", ".css", ".rst"}

    def read(self, item_ref: str) -> SourceItem:
        if item_ref.startswith("notewell:"):
            root, _, note = item_ref[len("notewell:"):].partition("#")
            if not note or "/" in note or ".." in note:
                raise ItemNotFound(f"invalid notewell ref {item_ref!r}")
            path = Path(root).expanduser() / "notes" / (note if note.endswith(".md") else f"{note}.md")
        else:
            path = Path(item_ref).expanduser()
        if path.suffix.lower() not in self.TEXT_SUFFIXES:
            raise ItemNotFound(f"refused: {path.name} is not a text/code output")
        return SourceItem(item_ref, "code", _clip(_read_text_file(path)), {"file": path.name})


_REAL = {
    "router-conversations": RouterAdapter,
    "hub-skills": HubAdapter,
    "test-runs": TestAdapter,
    "local-git": GitAdapter,
    "supporting-tools": SupportingToolsAdapter,
}


# ------------------------------------------------------------------ sample data (only with --sample / in tests)

_SAMPLES: dict[str, list[SourceItem]] = {
    "router-conversations": [
        SourceItem("conv-001", "conversation",
                   "Write a Python function to parse a CSV. Use snake_case, add type hints, and raise ValueError on bad rows."),
        SourceItem("conv-002", "conversation",
                   "Review this PR. Context: small CLI. Constraints: no new dependencies. Give a short checklist."),
    ],
    "hub-skills": [
        SourceItem("skill/csv-analyzer", "code",
                   "def summarize_rows(rows):\n    # count missing values per column\n    try:\n        return len(rows)\n"
                   "    except ValueError as exc:\n        raise RuntimeError('bad rows') from exc\n"),
    ],
    "test-runs": [
        SourceItem("run-017", "tests", "def test_summarize_rows_counts_missing():\n    assert summarize_rows([]) == 0\n"),
    ],
    "local-git": [
        SourceItem("commit/abc1234", "commits", "Fix CSV parser to reject empty headers"),
        SourceItem("commit/def5678", "commits", "Add tests for the summary output"),
    ],
    "supporting-tools": [
        SourceItem("tool/notes-3", "code", "class ReportBuilder:\n    pass\n"),
    ],
}


class SampleAdapter(BaseAdapter):
    """Sample-data adapter. Used ONLY with --sample (or sample=True in tests)."""

    sample = True

    def list_items(self) -> list[str]:
        return [i.ref for i in _SAMPLES.get(self.info.source_id, [])]

    def read(self, item_ref: str) -> SourceItem:
        for item in _SAMPLES.get(self.info.source_id, []):
            if item.ref == item_ref:
                return item
        raise ItemNotFound(f"{item_ref!r} not found in sample {self.info.source_id}")


def get_adapter(source_id: str, sample: bool = False, **opts: Any) -> BaseAdapter:
    if source_id not in SOURCES:
        raise KeyError(f"unknown source {source_id!r}; known: {', '.join(SOURCES)}")
    if sample:
        return SampleAdapter(SOURCES[source_id])
    return _REAL[source_id](SOURCES[source_id], **opts)
