# SkilLab V1 branches

The standalone [SkilLabV1](https://github.com/spiderth0n/SkilLabV1) repo is the V1 root, on its `main` branch. It started from the [`SkilLabV1` branch](https://github.com/spiderth0n/SkilLab/tree/SkilLabV1) of [SkilLab](https://github.com/spiderth0n/SkilLab), which remains unchanged; [SkilLab](https://github.com/spiderth0n/SkilLab) remains the stable project. Changes are not synced automatically between the two roots.

Each sub-repo has its own `<RepoName>-V1` branch, created from that repo's main head. SkilLabV1 connects them: `.gitmodules` sets `branch = <RepoName>-V1` for every submodule, and each submodule pointer is on its V1 head. The older `SkilLabV1` branches in the sub-repos are kept as they were.

| Repo | Branch | Base (main head) | Head |
|---|---|---|---|
| [SkilLabV1](https://github.com/spiderth0n/SkilLabV1/tree/main) (root) | `main` | 16556a1 (SkilLab `SkilLabV1`) | see the latest commit on `main` |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V1) | `SkilLab-Router-V1` | cf816a1 | 1ec7c61 |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V1) | `SkilLab-SKILLS-V1` | b95790f | faaaf6f |
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V1) | `SkilLab-hub-V1` | a15b8c8 | 1c1d1ef |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V1) | `SkilLab-test-V1` | 69fbc6c | 74d2711 |
| [SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V1) | `SkilLab-Ved-V1` | 8e3afc9 | 5c172ab (not a root submodule) |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V1) | `SkilLab-MalSkill-V1` | 18e1356 | 9ca2d11 |
| [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V1) | `SkilLab-SupTools-V1` | f487c3c | 3da0462 (not a root submodule) |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V1) | `SkilLab-Firebox-V1` | 3584006 | f9d651a |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V1) | `SkilLab-Firecracker-V1` | e659dd8 | 2b0b024 |
| [SkilLab-RAID](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V1) | `SkilLab-RAID-V1` | de77b45 (stub) | 6af6889 |
| [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V1) | `SkilLab-Lingo-V1` | 7b41bfc (stub) | 5d44a0b |

Style-twin work: capture and modulator in SkilLabV1 root on `main`, the dashboard step on `SkilLab-Router-V1`, the
custom package flow on `SkilLab-hub-V1`, the interview for people new to AI on `SkilLab-RAID-V1`,
the Language Engine on `SkilLab-Lingo-V1`. See [style-twin/README.md](style-twin/README.md).

To clone with the V1 branches: `git clone --recurse-submodules https://github.com/spiderth0n/SkilLabV1.git`,
then `git submodule foreach 'git checkout $(git config -f $toplevel/.gitmodules submodule.$name.branch)'`.
