# SkilLab V2 branches

The `SkilLabV2` branch of [SkilLab](https://github.com/spiderth0n/SkilLab/tree/SkilLabV2) is the V2 root, branched from the latest V1 root ([SkilLabV1](https://github.com/spiderth0n/SkilLabV1) `02343b0`). [SkilLab](https://github.com/spiderth0n/SkilLab) `main` remains the stable project and is untouched.

Each sub-repo has its own `<RepoName>-V2` branch created from its `<RepoName>-V1` head. `SkilLabV2` connects them: `.gitmodules` sets `branch = <RepoName>-V2` for every submodule, and each submodule pointer tracks its V2 head.

| Repo | V2 Branch | Head |
|---|---|---|
| [SkilLab](https://github.com/spiderth0n/SkilLab/tree/SkilLabV2) (root) | `SkilLabV2` | see latest commit on `SkilLabV2` |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V2) | `SkilLab-Router-V2` | `11468a6` |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V2) | `SkilLab-SKILLS-V2` | `78a97f2` |
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V2) | `SkilLab-hub-V2` | `9ccc02c` |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V2) | `SkilLab-test-V2` | `6e780c6` |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V2) | `SkilLab-Firebox-V2` | `c569da9` |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V2) | `SkilLab-Firecracker-V2` | `c99a81d` |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V2) | `SkilLab-MalSkill-V2` | `a882bd7` |
| [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V2) | `SkilLab-RAID-V2` | `d86146f` |
| [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V2) | `SkilLab-Lingo-V2` | `7a77b33` |
| [SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V2) | `SkilLab-Ved-V2` | `c6e3617` (separate repo) |
| [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V2) | `SkilLab-SupTools-V2` | `3da0462` (separate repo) |

## V2 break-fixes applied

1. **Real default model (Router):** Auto-selects local Ollama if reachable (prefers small models such as `qwen2.5:1.5b`), else the first configured real provider, else falls back to `fake` with a clear conversational warning and next options across CLI, Python, MCP, and HTTP.
2. **Verified sandboxing (Firebox, Firecracker, Router):** Added isolation verification suites covering deny-by-default egress lockdown (plus real Linux netns proof), filesystem confinement, resource limits, guaranteed teardown, and Router fail-closed behavior.
3. **Lingo QG (SKILLS, Lingo, Router):** Tamil and Bengali reached 100/100/100 alone and chained on `qwen2.5:1.5b` (seeds 42/43/44); Bengali is now routed natively. Hinglish improved to 80 alone / 63.64 chained and remains on Polyglot fallback until it reaches 100.
4. **Loose ends:** `providers set` is now session-only by default with explicit `--persist` / `--keyring` opt-in; Router `docs/index.html` updated to 1,384 skills; fixed root `test_candidates_follow_the_profile_traits` and Ved's DNS-sensitive SSRF/browser/news-RSS unit tests.
5. **V1-only parts carried forward:** `styletwin/` (capture & modulator) and `deploy/vps/` are present and verified on `SkilLabV2`.

To clone with the V2 branches:

```bash
git clone -b SkilLabV2 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
git submodule foreach 'git checkout $(git config -f $toplevel/.gitmodules submodule.$name.branch)'
```
