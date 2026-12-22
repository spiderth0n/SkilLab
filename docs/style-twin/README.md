# Style-twin pipeline

**Status: skeleton, on SkilLabV1.** Interfaces, dataclasses, sample-data stubs and a few unit tests only.
Nothing here is merged to main, published or packaged.

The style-twin pipeline learns *how you work* (your style, not your content) from conversations and past work
that you explicitly share, shows you what it found, and turns the parts you confirm into a custom skill draft
that routes like any other SkilLab skill.

| Step | Where it lives | Branch | What it does |
|---|---|---|---|
| 1. SkilLab-capture | root `styletwin/capture/` | `SkilLabV1` | Reads only sources you opted in, through stub adapters for the existing MCP/HTTP doors (Router, hub, test, supporting tools), and extracts typed style signals with provenance. |
| 2. SkilLab-modulator | root `styletwin/modulator/` | `SkilLabV1` | Builds a Style Profile (traits with confidence) and a Proficiency Vector, lists style conflicts, and proposes ranked candidate skills. |
| 3. Router dashboard step | SkilLab-Router `skillab_router/styletwin.py`, `/v1/style-twin/...`, `skillab-router style-twin`, MCP tools, `/app/style-twin.html` | `SkilLab-Router-V1` | Shows the style summary, the deciphered prompting level and the ranked skills; lets you confirm or edit before packaging. |
| 4. Custom package flow | SkilLab-hub `skillab_hub/styletwin_package.py` | `SkilLab-hub-V1` | Turns the confirmed skills and profile into a local draft skill (`SKILL.md` + `skill.yaml`) that becomes routable. Local draft only. |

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
   (schemas in [`schemas/`](schemas/)), per-trait confidence, style conflicts and ranked candidate skills.
4. **Review.** The Router dashboard step shows the summary, prompting level and ranked skills. You accept or
   reject skills and edit traits.
5. **Package.** The hub writes a local draft of the custom skill. It does not publish, open pull requests or
   import into SkilLab-SKILLS. Real packaging and release stay paused until the owner says otherwise.

## Try the skeleton

```bash
python -m styletwin sources
python -m styletwin opt-in router-conversations
python -m styletwin opt-in local-git --scope commit/abc1234
python -m styletwin modulate
python -m pytest -q tests
```

Every command's output ends with next options.

## Guardrails

See [guardrails.md](guardrails.md): the capture consent record, profile boundary rules, runtime policy options
and use of the existing audit log.

## Branches

See [../V1-BRANCHES.md](../V1-BRANCHES.md) for the V1 branch of every SkilLab repo.
