# SkilLab V2

This is the **SkilLabV2** branch of [SkilLab](https://github.com/spiderth0n/SkilLab). V2 is an independent development line for SkilLab's paid infrastructure: it identifies how a person uses AI, measures the gap to a complete combination of skills, and delivers that combination on a delivery machine. Root **`main`** remains the stable core; V2 reaches it only through pull requests. See [branches](docs/BRANCHES.md).

SkilLab combines the following repositories so that one clone gets every part. Together they turn a skill into something every agent can use, check that it works, keep it healthy, and send each request to the right skill and model.

| Part | Folder | What it does |
|---|---|---|
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V2) | `hub/` | Stores and lints skills, and converts them to other agents' formats (Claude, Cursor, Codex, Gemini, MCP and more). |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V2) | `test/` | Lints skills and scores them against the golden set before they ship. |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V2) | `skills/` | 1,384 skills: handy 578, coding 547, architecture 230, sentinel 29 ([manifest](https://github.com/spiderth0n/SkilLab-SKILLS/blob/SkilLab-SKILLS-V2/skills.manifest.json)). Sentinel healers repair broken output. |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V2) | `router/` | Picks the right skill for each request and runs it on a real model, auto-selected or chosen by you. Exposes 32 MCP tools. |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V2) | `firebox/` | Optional `runtime: firebox`: one Firecracker microVM per skill run (adapted from MIT-licensed pyro), MalSkill scan inside the VM, keys kept on the host. |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V2) | `malskill/` | Static gate that scans a skill's prompt, code, tool calls and MCP configs for malicious intent before import or execution; **Fix it** keeps a clean replacement and quarantines the original. |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V2) | `firecracker/` | Optional `runtime: firecracker`: one throwaway Firecracker microVM per skill run, with its own kernel, deny-by-default egress and keys kept on the host (Linux + KVM). |
| [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V2) | `raid/` | A short interview for people who have never used an AI. It learns how they work and hands a starting profile to the style-twin modulator, the Router and the Firebox VM. |
| [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V2) | `lingo/` | The Language Engine: works in the person's own language without turning the request into English first, and builds packs for new languages. |

[SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V2), the self-hosted voice assistant, and [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V2), the supporting tools, are separate repos rather than submodules. Ved calls RAID, Lingo and the Router.

## What is new in V2

- **Real default model:** the Router auto-selects local Ollama, then a configured real provider, and falls back to the offline fake model with a warning only if no real model is available. Provider keys set with `providers set` are session-only unless you opt in with `--persist` or `--keyring`. See [providers](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/docs/providers.md).
- **Verified sandboxing:** Firebox and Firecracker isolation checks cover egress lockdown, filesystem confinement, resource limits and teardown; the Router fails closed when a requested sandbox is unavailable. See [Router sandboxed execution](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#sandboxed-execution-optional).
- **Languages:** Lingo natively handles Hindi, Spanish, Tamil, Arabic, Bengali, Gujarati and Marathi, plus English. Hinglish goes through Polyglot. Its [automatic pack builder](https://github.com/spiderth0n/SkilLab-Lingo/blob/SkilLab-Lingo-V2/README.md#automatic-language-pack-builder) uses a registry of 437 languages and activates a new pack only when it scores 100 on the Quality Gate. Lingo is off by default; turn it on with `SKILLAB_LANGUAGE_ENGINE=on`.
- **Paid discovery package:** a consent-based study tracker, **draft** proficiency scoring and gap analysis, VM sizing, and a handover builder that delivers the complete skill combination only with a signed paid license. See [DISCOVERY-PACKAGE.md](docs/DISCOVERY-PACKAGE.md).
- **Promotion to core:** the V2-to-core workflow opens pull requests into stable `main` and never merges them. See [BRANCHES.md](docs/BRANCHES.md).

## Why I built it this way

I would rather curate skills than collect them, and I care more about whether a set is balanced than about how big it is. I also build in a delay on purpose, because the delay is what turns software from something you install into something you work with. The AI Twin comes from the same idea: it should read how a person needs an intelligent response, not just what is required.

## How it fits together

```text
any skill ──> hub (convert) ──> test (validate) ──> SKILLS (supply + heal) ──> Router (orchestrate) ──> your agent
```

The hub stores and converts a skill, test checks it against the golden-set threshold, and SKILLS stores it while Sentinel healers watch for drift. The Router runs it on OpenAI, Anthropic, xAI/Grok, Gemini, Emergent, Ollama, Cloudflare or Ved, or on the fake model for offline use. The core components are available as a CLI, a Python library, an MCP server and an HTTP API, and suggest what you can do next.

## Quickstart

```bash
git clone -b SkilLabV2 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab
./install.sh
. .venv/bin/activate
skillab-router route "Write a cold email to a new sales lead"
```

For Windows, component-only installs, Python, MCP and HTTP, see **[docs/INSTALL.md](docs/INSTALL.md)**. macOS installation is optional and follows the Linux steps.

**Next:** convert a skill with `skillab-hub add <skill folder>` and `skillab-hub convert <name> --to cursor`, check it with `skillab-test lint <skill folder>`, or route a request with `skillab-router route`.

## Style-twin pipeline

<a id="style-twin-pipeline-skeleton-on-skillabv1"></a>

The style-twin pipeline (a skeleton, carried forward from V1) learns your working style from conversations and past work you explicitly opt in to, shows it to you for review, and turns what you confirm into a local draft custom skill. Capture and modulation live in [`styletwin/`](styletwin/); see [docs/style-twin/README.md](docs/style-twin/README.md) and the [guardrails](docs/style-twin/guardrails.md).

## Router processing features

<a id="p-delay-and-skimmer-on-skillabv1"></a>

The Router also provides optional [P-Delay](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#p-delay-professional-delay) (a pause before a skill runs), [Skimmer](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#skimmer) (trims a prompt to the user's keywords), [Polyglot](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#polyglot) (translates other languages through English and back) and [Balance](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#balance) (advises on the mix of skill tiers). They are off by default and can be chained; each linked section documents its commands and settings.

## VPS deploy

<a id="vps-deploy-draft-on-skillabv1"></a>

[Deploy SkilLab on a VPS](deploy/vps/README.md) runs the Router, the hub and Ved with Docker Compose. It is a draft deployment and has not yet been run with Docker by the author.

## Quality gates

CI runs on Linux, Windows and macOS for the cross-platform components. A nightly job tests with a real model, and the golden-set gate holds 20 skills to a 72.0 baseline; details are in [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/blob/SkilLab-SKILLS-V2/README.md#golden-set-and-quality-gate). New language packs and delivered skill combinations must score 100 together. The [SkilLab Project board](https://github.com/users/spiderth0n/projects/2) tracks the gate status, and the [SkilLabV2 board](https://github.com/users/spiderth0n/projects/4) tracks V2 work.

## License

See [LICENSE](LICENSE). Other repositories and imported skills may have their own licenses; see each repository.

Stable SkilLab landing page: https://spiderth0n.github.io/SkilLab/
