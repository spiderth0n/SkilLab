# SkilLab V2 Discovery Package Pipeline

SkilLab V2 turns SkilLab into sellable infrastructure for a paid **Discovery Package**.
Proficiency scoring is the front of the sale: it shows the person their current level and the gap to the complete skill combination, which is the product being delivered.

1. **Identify ([`study_tracker.py`](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/src/skillab_router/discovery/study_tracker.py) + Ved `discovery_intake.py`)**: Consent-first 7- or 14-day local AI usage tracker with clear privacy notice, pause/resume/stop/delete controls, data minimization, and automatic PII scrubbing via `pii-scrubber`.
2. **Absorb ([`proficiency.py`](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/src/skillab_router/discovery/proficiency.py) — DRAFT)**: Scores current proficiency across 6 capability areas and computes the gap to a complete, Router-assembled skill combination. See [`docs/PROFICIENCY-SCORING-SPEC.md`](PROFICIENCY-SCORING-SPEC.md).
3. **Virtualize ([`vm_sizing.py`](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/src/skillab_router/discovery/vm_sizing.py))**: Deterministic, explainable Firebox/Firecracker microVM sizing with isolation groups (`untrusted_sandbox`, `networked_isolated`, `core_trusted`, `language_runtime`), resource limits, and concurrency scaling.
4. **Implement ([`handover.py`](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/src/skillab_router/discovery/handover.py))**: Paid handover builder (never free) priced by proficiency gap using a configurable placeholder price table. Gated behind an offline-verified HMAC-SHA256 signed entitlement (no stored secrets, no payment API keys) and a strict **QG = 100 chained** check. Outputs `delivery_manifest.json`, `docker-compose.override.yml` (pairing with `deploy/vps/docker-compose.yml`), `.env.template`, and `README-HANDOVER.md`.

## Interfaces (Any Agent, Any OS)

- **Python library**: `from skillab_router import discovery`
- **CLI**: `skillab-router discovery {start|intake|record|profile|pause|stop|delete|score|size-vms|quote|handover}`
- **MCP tools**: `discovery_study`, `discovery_proficiency_score`, `discovery_vm_sizing`, `discovery_handover`
- **HTTP API**: `POST /v1/discovery/{study|proficiency|vm-sizing|handover/quote|handover/build}`

Run `skillab-router discovery <command> --help` for the options of each CLI command.
The Router's [tools.manifest.json](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/tools.manifest.json) defines the MCP tools.
