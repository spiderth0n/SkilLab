# Style-twin pipeline

**Status: on SkilLabV2.** Capture now reads real sources (Router, hub, SkilLab-test, local git, SupTools outputs)
through their existing HTTP/CLI surfaces; sample data is kept only behind `--sample` and in tests.
The pipeline on this branch reaches stable SkilLab only through pull requests; it is not published or packaged.

The style-twin pipeline learns *how you work* (your style, not your content) from conversations and past work
that you explicitly share, shows you what it found, and turns the parts you confirm into a custom skill draft
that routes like any other SkilLab skill.

| Step | Where it lives | Branch | What it does |
|---|---|---|---|
| 1. SkilLab-capture | root `styletwin/capture/` | `SkilLabV2` | Reads only sources and items you opted in and listed, through real adapters for the existing HTTP/CLI doors (Router, hub, test, supporting tools), and extracts typed style signals with provenance. |
| 2. SkilLab-modulator | root `styletwin/modulator/` | `SkilLabV2` | Builds a Style Profile (traits with confidence) and a Proficiency Vector, lists style conflicts, and proposes ranked candidate skills. |
| 3. Router dashboard step | SkilLab-Router `skillab_router/styletwin.py`, `/v1/style-twin/...`, `skillab-router style-twin`, MCP tools, `/app/style-twin.html` | `SkilLab-Router-V2` | Shows the style summary, the deciphered prompting level and the ranked skills; lets you confirm or edit before packaging. |
| 4. Custom package flow | SkilLab-hub `skillab_hub/styletwin_package.py` | `SkilLab-hub-V2` | Turns the confirmed skills and profile into a local draft skill (`SKILL.md` + `skill.yaml`) that becomes routable. Local draft only. |

Someone with no AI history has nothing to capture. For them I built [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V2)
(`raid/`): an interview, spoken by Ved or typed, whose answers become the same StyleSignals and go through the same modulator.

## Pipeline

```mermaid
flowchart LR
  U[You: opt in per source] -->|consent record, local| C[SkilLab-capture<br/>opt-in sources only]
  C -->|StyleSignal + provenance| M[SkilLab-modulator]
  M -->|Style Profile + Proficiency Vector<br/>confidence + conflicts + candidates| R[Router dashboard step<br/>review, confirm or edit]
  R -->|confirmed skills + profile| H[hub custom package<br/>local draft SKILL.md + skill.yaml]
  H -.->|routable custom skill, after review| RT[Router]
  C -.-> A[(existing local audit log)]
  M -.-> A
  R -.-> A
  H -.-> A
```

## Data flow

1. **Consent.** Nothing is captured by default. `python -m styletwin opt-in <source>` writes a consent record
   under `~/.skillab/styletwin/consent.json` (or `$SKILLAB_STYLETWIN_HOME`).
2. **Capture.** `python -m styletwin capture` reads only opted-in sources, honours per-source scope, and keeps
   short derived labels (for example `naming = snake_case`) with provenance (source id, item ref, consent id).
3. **Modulate.** `python -m styletwin modulate` produces the Style Profile and Proficiency Vector
   (schemas in [`schemas/`](schemas/)), per-trait confidence, style conflicts and ranked candidate skills. Candidate skills are real SkilLab-SKILLS library ids, matched from the profile's style traits against the library (the SkilLab-SKILLS checkout, or the Router's bundled skill index); when nothing matches, or no library can be read, the list is empty and candidates_note says why.
   `modulate --out profile.json` writes that output to a file the Router can load directly.
4. **Review.** The Router dashboard step loads that file (or shows the built-in sample until one is loaded), saves
   the review state locally so it survives a restart, and shows the summary, prompting level and ranked skills. You accept or
   reject skills and edit traits.
5. **Package.** If the skill mix passes the Balance check and a delay is set, the hub writes a local draft of the custom skill. It does not publish, open pull requests or
   import into SkilLab-SKILLS. Real packaging and release stay paused until the owner says otherwise.

## Capture sources (real reads)

Capture reads only through surfaces that already exist. It uses the Python standard library (`urllib`) and
local CLI calls, and never sends tokens.

| Source id | Real read surface | Consent scope entries (items you share) |
|---|---|---|
| `router-conversations` | Router HTTP `GET /v1/sessions/{id}` (shared sessions) and `GET /v1/audit-log` (routing decisions keep the request text). Base URL: `--router-url`, `$SKILLAB_STYLETWIN_ROUTER_URL`, default `http://127.0.0.1:8788`. Sessions are readable later only if the Router persists them (`SKILLAB_ROUTER_PERSIST=1`); audit-log entries persist regardless. A Router that requires `SKILLAB_ROUTER_TOKEN` is reported as unreachable. | `session/<id>`, `audit/<seq>`, `audit/session/<id>` |
| `hub-skills` | hub CLI `skillab-hub --json show <name>` (same data as MCP `get_skill`), or a local draft folder from `skillab-hub style-twin-draft`. Library: `$SKILLAB_STYLETWIN_HUB_HOME`, CLI: `$SKILLAB_HUB_BIN`. | `skill/<name>[@version]`, `draft:<dir>` |
| `test-runs` | SkilLab-test CLI `skillab-test show <run> --json` (same data as MCP `get_result`). Runs home: `$SKILLAB_STYLETWIN_TEST_HOME`, CLI: `$SKILLAB_TEST_BIN`. | `run/<run-id>` |
| `local-git` | `git log` / `git show` (read-only) of local repository paths the consent names; commit messages plus added lines. `.env` and secret-looking files in a commit are skipped. | `<repo-path>` (its last 20 commits), `<repo-path>#<commit>` |
| `supporting-tools` | Selected SupTools output files by path, for example Notewell notes. Notewell's CLI has no read command for one note, so the note file is read directly. | `<file-path>`, `notewell:<vault-root>#<note>` |

The MCP servers of Router, hub and test expose the same reads as these HTTP/CLI doors; capture uses HTTP and the
CLIs so it stays stdlib-only and needs no running MCP client.

If a source is unreachable, it is listed under `unavailable` with the reason, the other sources are still read,
and sample data is never substituted. Items that do not exist, or that are refused (secret files), are listed
under `missing`.

## Try it

```bash
python -m styletwin capture sources --check          # list sources, how to name items, reachability
python -m styletwin opt-in router-conversations --scope session/shared-chat
python -m styletwin opt-in local-git --scope ~/projects/my-repo
python -m styletwin capture                          # real reads, only listed items
python -m styletwin capture --consent ./shared-consent.json
python -m styletwin modulate --out profile.json      # write the modulator output for the Router dashboard
skillab-router style-twin load --profile profile.json
python -m styletwin capture --sample                 # the skeleton's sample data, only when asked
python -m pytest -q tests
```

Every command's output ends with next options.

## Guardrails

See [guardrails.md](guardrails.md): the capture consent record, profile boundary rules, runtime policy options
and use of the existing audit log.

## Branches

See [../BRANCHES.md](../BRANCHES.md) for the branches of every SkilLab repo.
