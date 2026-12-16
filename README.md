# SkilLab

One project, four parts. SkilLab turns any skill into something every agent can use, checks that it works, keeps it healthy, and sends each request to the right skill and model.

| Part | Folder | What it does |
|---|---|---|
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub) | `hub/` | **Converts.** Takes a skill from any format and turns it into the standard SkilLab skill format. |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test) | `test/` | **Validates.** Lints skills and scores them against the golden set before they ship. |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS) | `skills/` | **Supplies and heals.** 534 skills in four tiers (handy, coding, architecture, sentinel), and the sentinel healers repair broken output. |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router) | `router/` | **Orchestrates.** Picks the right skill for each request and runs it on the model you choose, with 9 providers and keys kept on your machine. |

## How it fits together

```
any skill ──> hub (convert) ──> test (validate) ──> SKILLS (supply + heal) ──> Router (orchestrate) ──> your agent
```

A skill comes in through **hub**. **test** passes it only if it beats the golden-set threshold. It then lives in **SKILLS**, where sentinel healers watch for drift. **Router** matches each request to a skill and runs it on OpenAI, Anthropic, xAI/Grok, Gemini, Emergent, Ollama, Cloudflare, Friday or a fake model.

Every part works for any agent on any OS: as a CLI, a Python library, an MCP server or an HTTP API. Each one also suggests what you can do next.

## Get started

```bash
git clone --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab
```

Then open the README in the folder you need. **Next:** convert a skill with `hub/`, gate it with `test/`, browse `skills/`, or route a request with `router/`.

## Quality gates

Every part runs CI on every OS. A nightly test runs against a real model, and the golden-set gate holds 20 skills to a 72.0 baseline. The [SkilLab Project board](https://github.com/users/spiderth0n/projects/2) tracks the gate status.

Landing page: https://spiderth0n.github.io/SkilLab/
