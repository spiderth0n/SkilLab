# SkilLabV1

SkilLabV1 is the standalone V1 project. Its `main` branch started from the `SkilLabV1` branch of [SkilLab](https://github.com/spiderth0n/SkilLab), and every submodule tracks its repo's V1 branch ([docs/V1-BRANCHES.md](docs/V1-BRANCHES.md)). [SkilLab](https://github.com/spiderth0n/SkilLab) remains the stable project.

I started SkilLab as four repos: hub, test, SKILLS and the Router, and I added each one here as a submodule. Later I added Firebox, MalSkill, Firecracker, RAID and Lingo the same way, so this one clone still gets every part. I set them up so that together they turn a skill into something every agent can use, check that it works, keep it healthy, and send each request to the right skill and model.

The table lists what each part does:

| Part | Folder | What it does |
|---|---|---|
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub) | `hub/` | Stores and lints skills, and converts them out to other agents' formats (Claude, Cursor, Codex, Gemini, MCP and more). |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test) | `test/` | Lints skills and scores them against the golden set before they ship. |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS) | `skills/` | 1,384 skills in four tiers (handy, coding, architecture, sentinel), and the sentinel healers repair broken output. |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router) | `router/` | Picks the right skill for each request and runs it on the model you choose, with 9 providers and keys kept on your machine. |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox) | `firebox/` | Optional `runtime: firebox` for the router: one Firecracker microVM per skill run (adapted from MIT-licensed pyro), MalSkill scan inside the VM, keys kept on the host. |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill) | `malskill/` | Static gate that scans a skill's prompt, code, tool calls and MCP configs for malicious intent before import or execution; the library operator's **Fix it** keeps a clean replacement and quarantines the original. |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker) | `firecracker/` | Optional `runtime: firecracker` for the router: one throwaway Firecracker microVM per skill run, with its own kernel, deny-by-default egress and keys kept on the host (Linux + KVM). |
| [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V1) | `raid/` | A short interview for people who have never used an AI. It learns how they work and hands a starting profile to the style-twin modulator, the Router and the Firebox VM. |
| [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V1) | `lingo/` | The Language Engine. It understands and trims a request in the person's own language (Hindi, Spanish, Tamil, Arabic), without turning it into English first. Bengali and Hinglish are recognized but not supported yet, so Polyglot handles them, with a note. Off by default; Polyglot also covers Chinese and the other languages. Ved uses it for interviews and voice or text input when it is installed and SKILLAB_LANGUAGE_ENGINE=on. |

[SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V1), the self-hosted voice assistant, and [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V1), the supporting tools, are separate repos rather than submodules of this one. Ved calls RAID, Lingo and the Router.

## Why I built it this way

I would rather curate skills than collect them, and I care more about whether a set is balanced than about how big it is. I also build in a delay on purpose, because the delay is what turns software from something you install into something you work with. The AI Twin comes from the same idea: it should read how a person needs an intelligent response, not just what is required.

## How it fits together

```
any skill ──> hub (convert) ──> test (validate) ──> SKILLS (supply + heal) ──> Router (orchestrate) ──> your agent
```

I had **hub** store a skill and convert it out to whichever agent format you need. I made **test** pass a skill only if it beats the golden-set threshold. The skill then lives in **SKILLS**, where I had the sentinel healers watch for drift. I built **Router** to match each request to a skill and run it on OpenAI, Anthropic, xAI/Grok, Gemini, Emergent, Ollama, Cloudflare, Ved or a fake model.

I made every part work for any agent on any OS: as a CLI, a Python library, an MCP server or an HTTP API. I also made each one suggest what you can do next.

## Quickstart

```bash
git clone --recurse-submodules https://github.com/spiderth0n/SkilLabV1.git
cd SkilLabV1
./install.sh                     # creates .venv, installs router, hub, test and lingo, plus the skills dependencies
. .venv/bin/activate
skillab-router route "Write a cold email to a new sales lead"
```

I made install.sh install the skills dependencies rather than the skills package, because installing the package left skills/*.egg-info behind in the checkout. I made that first route run on the built-in fake model, so you don't need any API keys. I also made the router find `skills/` on its own, so you only set `SKILLAB_SKILLS_PATH` to use a skills checkout somewhere else. On Windows, run the same `pip install -e router -e hub -e test -e lingo` steps inside a venv.

To use a real model, set the provider first, for example `export SKILLAB_ROUTER_PROVIDER=ollama:qwen2.5:1.5b`.

**Next:** convert a skill with `skillab-hub add <skill folder>` and `skillab-hub convert <name> --to cursor`, check it with `skillab-test lint <skill folder>`, or route a request with `skillab-router route`.

## Style-twin pipeline (skeleton, on SkilLabV1)

I kept the style-twin pipeline as a skeleton. I designed it to learn your working style from conversations and past work you explicitly opt in, show it to you for review, and turn what you confirm into a local draft custom skill. Capture and modulator live in [`styletwin/`](styletwin/); see [docs/style-twin/README.md](docs/style-twin/README.md) and the [guardrails](docs/style-twin/guardrails.md). The V1 branch of every repo is listed in [docs/V1-BRANCHES.md](docs/V1-BRANCHES.md).

## P-Delay and Skimmer (on SkilLabV1)

I added these as two independent skills in the V1 library and wired them into SkilLab-Router on `SkilLab-Router-V1`:

- **P-Delay (Professional Delay)**, `p-delay`, handy tier: I made it a configurable pause before a skill runs. Benefits: a considered response reads as more deliberate; pacing makes gaps read as natural when the system is busy; the pause is a throttle and backpressure window that spreads out bursts and helps avoid quota or rate-limit exhaustion (it does not restore tokens). Defaults: handy 400 ms, coding 800 ms, architecture 1500 ms, sentinel 1500 ms; overrides per skill, per request and from the style-twin delay preference; `SKILLAB_PDELAY=off` turns it off. A style-twin package must have its own delay value, and packaging stops without one.
- **Skimmer**, `skimmer`, Sentinel tier: I made it skim a prompt down to the user's own keywords, keeping their order and wording and adding nothing; it can use personal keyword patterns from a style-twin profile.

I kept both opt-in, and I made them chainable (Skimmer then P-Delay) with `SKILLAB_CHAIN_SKIMMER_PDELAY=1`. Details: SkilLab-Router README, sections "P-Delay (Professional Delay)", "Skimmer" and "Combining Skimmer and P-Delay".

I added **Polyglot** (`polyglot`, Handy tier) so you can write in your own language: it detects the language, works on a standardized English prompt, shows that prompt in a confirmation line in your language and translates the reply back. I left it off by default; turn it on with `SKILLAB_POLYGLOT=on`, or `route --polyglot`. The chain Polyglot, then Skimmer, then P-Delay: `SKILLAB_CHAIN_POLYGLOT_SKIMMER_PDELAY=1`. Details: SkilLab-Router README, section "Polyglot".

I added **Balance** (`balance`, architecture tier) to judge the mix of tiers in a set of skills against your style-twin proficiency vector and suggest a corrective mix when, say, coding crowds out everything else. Before a skill runs I made it only advise, and I left it off by default; turn it on with `SKILLAB_BALANCE=on`, or `route --balance`. On a style-twin package I made it always run, so a mix that leans too far one way is not packaged. The proficiency scores are still placeholders, so the advice is only as good as that vector. Details: SkilLab-Router README, section "Balance".

## VPS deploy (draft, on SkilLabV1)

I added [`deploy/vps/`](deploy/vps/README.md) to run the Router, the hub and Ved with docker compose on a 2-core, 4 GB
VPS, with the catalog on a volume. Firebox runs there as microVMs nested in a container, with its lockdown defaults
baked in, but only if the VPS exposes `/dev/kvm`; many cheap plans don't, and the fallback is to leave Firebox off.
A nightly discovery job on the VPS only writes reports; pull requests and imports stay in GitHub Actions. I haven't run
the compose file, because Docker isn't installed on my machine.

## Quality gates

I set up CI so every part runs it on every OS. I added a nightly test against a real model, and I set the golden-set gate to hold 20 skills to a 72.0 baseline. The [SkilLab Project board](https://github.com/users/spiderth0n/projects/2) tracks the gate status.

Stable SkilLab landing page: https://spiderth0n.github.io/SkilLab/
