# SkilLab on a VPS (2 cores, 4 GB RAM)

I wrote this deploy path so the Router, the hub and Ved can run together on one small server, with Firebox next to
them when the server can host microVMs. **I have not run it.** Docker is not installed on my machine, so I only
checked `docker-compose.yml` by parsing it as YAML. Expect to fix small things on the first real start.

## What runs

| Service | Port (bound to 127.0.0.1) | Notes |
|---|---|---|
| `router` | 8788 | HTTP API, `/mcp`, PWA. Built from `router/` (SkilLab-Router-V1). |
| `hub` | 8765 | `skillab-hub serve`. Built from `hub/` (SkilLab-hub-V1). |
| `ved` | 8000 | Ved server. Built from a `SkilLab-Ved` clone next to the root (Ved is not a submodule), on SkilLab-Ved-V1. |
| `ollama` | none | Local model for Ved. |
| `firebox` (profile `firebox`) | 8080 inside the container | Firecracker microVMs nested in a privileged container. |
| `discovery` (profile `discovery`) | none | Nightly read-only discovery and sweep; writes reports to a volume. |

The catalog lives on the `catalog` volume (mounted at `/catalog` in the router, hub and discovery). The Router uses its
bundled catalog unless you set `SKILLAB_ROUTER_CATALOG` to a manifest on that volume. Router state, the audit log and
the style-twin state live on `router-data`.

Memory limits add up to about 3.5 GB with Firebox, which leaves room for the OS on a 4 GB server. Ved with a local
model is the heaviest part; pick a small `VED_MODEL`.

## Start

```bash
git clone -b SkilLabV1 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab && git submodule foreach 'git checkout $(git config -f $toplevel/.gitmodules submodule.$name.branch)'
git clone -b SkilLab-Ved-V1 https://github.com/spiderth0n/SkilLab-Ved.git ../SkilLab-Ved
cd deploy/vps
cp .env.example .env      # then fill in the keys yourself
docker compose up -d --build
docker compose --profile discovery up -d
docker compose --profile firebox up -d --build   # only with /dev/kvm, see below
```

All ports bind to 127.0.0.1. Reach them through an SSH tunnel or an HTTPS reverse proxy; don't publish them openly.

## Keys

`SKILLAB_ROUTER_KEY` is the shared key for the Router HTTP API and `/mcp`. `VED_API_KEY` is Ved's key; Ved refuses to
listen on 0.0.0.0 without one. Both are passed as environment variables from `.env`. `.env.example` has empty values,
and `.env` is gitignored. I never generate, store or commit keys. With no `SKILLAB_ROUTER_KEY`, Router auth is off and
it logs a warning, which is fine only while the port stays on localhost.

## Firebox needs nested virtualization

Firebox runs Firecracker microVMs, and inside a container that means nested virtualization: the VPS must expose
`/dev/kvm` to the guest. **Many cheap VPS plans do not offer this.** Check before you rely on it:

```bash
ls -l /dev/kvm     # must exist on the VPS
```

The `firebox` service is `privileged` and maps `/dev/kvm`, because it creates the `fcbr0` bridge and iptables rules.
The Firebox lockdown defaults are baked in (`FIREBOX_LOCKDOWN=on`, bridge `fcbr0`, proxy port `8787`), and the
entrypoint applies `scripts/firebox-egress.sh` before pyro starts, so guests have no egress except the secret proxy.

The guest kernel and rootfs are not in the image. Build them once into the `firebox-data` volume:

```bash
docker compose --profile firebox exec firebox sh -c 'pyro build-kernel && pyro build-image minimal'
docker compose --profile firebox restart firebox
```

**Fallback without /dev/kvm:** leave the `firebox` profile off. The Router, hub and Ved run without it. The Router's
only non-microVM runtime is `fake`, which runs in-process and is meant for tests, so it is not a sandbox. Without KVM
there is no microVM isolation; treat skills as running with the Router's own checks (MalSkill, Sentinel) only.

## Nightly discovery on the VPS is read-only

The `discovery` service wakes at 20:30 UTC (02:00 IST) by default, copies the mounted SkilLab-SKILLS checkout, and runs
`python -m tools.discovery discover` and `python -m tools.discovery sweep`. Reports go to the `discovery-reports`
volume as `discovery-<date>.md`:

```bash
docker compose --profile discovery exec discovery ls /reports
```

It gets no GitHub token and never pushes, opens pull requests or issues, or imports skills. Pull requests and imports
stay in GitHub Actions (`nightly-discovery.yml` in SkilLab-SKILLS), which uses only its per-run `GITHUB_TOKEN`.
Unauthenticated GitHub search has low rate limits, so the VPS list can be shorter than the Actions run.

## Backups

Encrypted backups of the audit log and style-twin state are described in the SkilLab-Router README
("Encrypted backup and restore"). Remember that revoking style-twin consent does not delete old backup archives.
