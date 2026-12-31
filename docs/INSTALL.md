# Install and run SkilLab V2

This is the canonical installation guide for SkilLab V2. Install from source on GitHub; these instructions do not assume a published PyPI package. Python 3.11 or newer is required; SkilLab-Router and Ved support Python 3.11–3.13. For stable or V1, see [BRANCHES.md](BRANCHES.md).

## Linux and macOS (optional)

```bash
git clone -b SkilLabV2 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab
./install.sh                     # creates .venv and installs Router, hub, test, Lingo and skills dependencies
. .venv/bin/activate
```

`install.sh` initializes the submodules and installs the skills dependencies (PyYAML and JSON Schema) rather than the skills package itself, which would leave `skills/*.egg-info` in the checkout.

## Windows (PowerShell)

```powershell
git clone -b SkilLabV2 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e router -e hub -e test -e lingo
python -m pip install pyyaml jsonschema
$env:SKILLAB_SKILLS_PATH = (Resolve-Path .\skills).Path
```

In Windows Command Prompt, activate with `.venv\Scripts\activate.bat` and set a variable with `set NAME=value`. WSL users can follow the Linux instructions. On Linux and macOS, set a variable with `export NAME=value`.

The Router finds `skills/` in a full clone. Set `SKILLAB_SKILLS_PATH` only when the skills checkout is elsewhere.

## Use the four interfaces

Activate the virtual environment first. The Router chooses a real model automatically; see [provider selection](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/docs/providers.md#choosing-a-provider). To run offline, set `SKILLAB_ROUTER_PROVIDER=fake`.

| Interface | Start | Example |
| --- | --- | --- |
| CLI | `skillab-router --help` | `skillab-router route "Write a cold email to a new sales lead"` |
| Python | use the activated environment | `Router(RouterConfig()).route(...)`, as below |
| MCP (stdio) | `skillab-router-mcp` (or `skillab-router mcp`) | Configure the MCP client with command `skillab-router-mcp`; see the [32 Router MCP tools](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md#mcp) |
| HTTP | `skillab-router serve` | Open http://127.0.0.1:8788/docs for the OpenAPI docs, or send `POST /v1/route` |
| MCP over HTTP | `skillab-router serve` | http://127.0.0.1:8788/mcp |

```python
from skillab_router import Router, RouterConfig

router = Router(RouterConfig())
res = router.route("Write a cold email to a new sales lead")
print(res.display)
```

HTTP example on Linux and macOS:

```bash
curl -s localhost:8788/v1/route -H 'content-type: application/json' -d '{"request": "Create an incident postmortem"}'
```

Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8788/v1/route -ContentType 'application/json' -Body '{"request": "Create an incident postmortem"}'
```

An MCP client configuration:

```json
{ "mcpServers": { "skillab-router": { "command": "skillab-router-mcp" } } }
```

If the MCP client cannot find the command, use the full path to `skillab-router-mcp` inside `.venv/bin` (Linux, macOS) or `.venv\Scripts` (Windows). Keep HTTP servers on localhost, or set the authentication key described in the component README before exposing them.

## Install a single component

Some V2 package metadata still resolves cross-repository dependencies from the default `main` branch: the Router's MalSkill dependency and its optional ecosystem and sandbox extras, the SKILLS development and ecosystem extras, and Firecracker's `router` extra. Installing a component after these dependencies installs that checkout's version, but reinstalling those extras can fetch `main` again.

Install components from the root of a V2 clone:

| Component | Install and reference |
| --- | --- |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/blob/SkilLab-SKILLS-V2/README.md) | `python -m pip install pyyaml jsonschema` |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill/blob/SkilLab-MalSkill-V2/README.md) | `python -m pip install -e malskill` |
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub/blob/SkilLab-hub-V2/README.md) | `python -m pip install -e hub` |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test/blob/SkilLab-test-V2/README.md) | `python -m pip install -e test` |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router/blob/SkilLab-Router-V2/README.md) | `python -m pip install -e router` |
| [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/blob/SkilLab-Lingo-V2/README.md) | `python -m pip install -e lingo` |
| [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/blob/SkilLab-RAID-V2/README.md) | `python -m pip install -e raid` |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker/blob/SkilLab-Firecracker-V2/README.md) | `python -m pip install -e firecracker` |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox/blob/SkilLab-Firebox-V2/README.md) | `python -m pip install -e firebox/sdk/python -e firebox/skillab` |

A single repository can also be installed directly from its V2 branch, for example:

```bash
pip install "git+https://github.com/spiderth0n/SkilLab-hub@SkilLab-hub-V2"
```

## Platform-specific components

- **Firebox and Firecracker:** real microVMs need Linux with KVM (`/dev/kvm`). See their READMEs for Windows and macOS test support.
- **Ved:** clone [SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V2) separately. Its README covers Docker, native Linux, Windows, WSL and macOS.
- **SupTools:** clone [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V2) separately with `--recurse-submodules`.
- **Server deployment:** see [deploy/vps](../deploy/vps/README.md).

## Package a component with Replin

[Replin](https://github.com/spiderth0n/Replin) turns an MCP server into plugins for Claude Desktop, generic MCP clients, Android and iOS.

```bash
pip install git+https://github.com/spiderth0n/Replin
replin convert path/to/replin.manifest.json --target claude_desktop --out dist
```

Other targets are `generic_mcp`, `android_shell` and `ios_shell`. Android and iOS targets produce host-app starter code.

| Component | Manifest |
| --- | --- |
| SkilLab-Router | `replin.manifest.json` |
| SkilLab-SKILLS | `replin/sample-manifest.json` (also `replin.manifest.json`) |
| SkilLab-hub | `replin/sample-manifest.json` |
| SkilLab-test | `replin/sample-manifest.json` (also `replin.manifest.json`) |
