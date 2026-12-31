# SkilLab branches

This is the canonical description of the SkilLab branch model.

| Line | Purpose |
| --- | --- |
| Stable core | Every repo's `main` branch is the stable core and the final merge base. |
| V1 | Development line where new work is built and checked before moving to stable. The separate [SkilLabV1](https://github.com/spiderth0n/SkilLabV1) repo is the V1 root, on its `main` branch. |
| V2 | Independent development line for bigger changes. Root V2 is `SkilLab` branch `SkilLabV2`. V2 is built with guidance from the skills on stable SkilLab-SKILLS `main`. |

Changes are not synced automatically between the lines. V2 reaches the stable core **only through pull requests**, which are never merged automatically. Root SkilLab, SkilLab-Router, SkilLab-SKILLS and SkilLab-Lingo have `.github/workflows/v2-to-core-pr.yml`: a push to their V2 branch, or a manual run, opens or refreshes a pull request into that repo's `main` using the built-in `GITHUB_TOKEN`. The other repos reach core through a normal pull request. Language packs also have the promotion command described in [SkilLab-Lingo](https://github.com/spiderth0n/SkilLab-Lingo/blob/SkilLab-Lingo-V2/README.md#automatic-language-pack-builder).

## Repository branches

| Repo | Stable | V1 | V2 | Root folder |
| --- | --- | --- | --- | --- |
| SkilLab | [main](https://github.com/spiderth0n/SkilLab/tree/main) | [SkilLabV1](https://github.com/spiderth0n/SkilLab/tree/SkilLabV1) | [SkilLabV2](https://github.com/spiderth0n/SkilLab/tree/SkilLabV2) | root |
| SkilLab-Router | [main](https://github.com/spiderth0n/SkilLab-Router/tree/main) | [SkilLab-Router-V1](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V1) | [SkilLab-Router-V2](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V2) | `router/` |
| SkilLab-SKILLS | [main](https://github.com/spiderth0n/SkilLab-SKILLS/tree/main) | [SkilLab-SKILLS-V1](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V1) | [SkilLab-SKILLS-V2](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V2) | `skills/` |
| SkilLab-hub | [main](https://github.com/spiderth0n/SkilLab-hub/tree/main) | [SkilLab-hub-V1](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V1) | [SkilLab-hub-V2](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V2) | `hub/` |
| SkilLab-test | [main](https://github.com/spiderth0n/SkilLab-test/tree/main) | [SkilLab-test-V1](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V1) | [SkilLab-test-V2](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V2) | `test/` |
| SkilLab-Firebox | [main](https://github.com/spiderth0n/SkilLab-Firebox/tree/main) | [SkilLab-Firebox-V1](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V1) | [SkilLab-Firebox-V2](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V2) | `firebox/` |
| SkilLab-Firecracker | [main](https://github.com/spiderth0n/SkilLab-Firecracker/tree/main) | [SkilLab-Firecracker-V1](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V1) | [SkilLab-Firecracker-V2](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V2) | `firecracker/` |
| SkilLab-MalSkill | [main](https://github.com/spiderth0n/SkilLab-MalSkill/tree/main) | [SkilLab-MalSkill-V1](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V1) | [SkilLab-MalSkill-V2](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V2) | `malskill/` |
| SkilLab-RAID | [main](https://github.com/spiderth0n/SkilLab-RAID/tree/main) | [SkilLab-RAID-V1](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V1) | [SkilLab-RAID-V2](https://github.com/spiderth0n/SkilLab-RAID/tree/SkilLab-RAID-V2) | `raid/` |
| SkilLab-Lingo | [main](https://github.com/spiderth0n/SkilLab-Lingo/tree/main) | [SkilLab-Lingo-V1](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V1) | [SkilLab-Lingo-V2](https://github.com/spiderth0n/SkilLab-Lingo/tree/SkilLab-Lingo-V2) | `lingo/` |
| SkilLab-Ved | [main](https://github.com/spiderth0n/SkilLab-Ved/tree/main) | [SkilLab-Ved-V1](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V1) | [SkilLab-Ved-V2](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V2) | separate repo |
| SkilLab-SupTools | [main](https://github.com/spiderth0n/SkilLab-SupTools/tree/main) | [SkilLab-SupTools-V1](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V1) | [SkilLab-SupTools-V2](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V2) | separate repo |

Root `.gitmodules` sets the matching sub-repo branch for every submodule. A recursive clone checks out the commits recorded by root. Ved and SupTools are separate repos, not root submodules.

To work on the V2 branches themselves after cloning:

```bash
git clone -b SkilLabV2 --recurse-submodules https://github.com/spiderth0n/SkilLab.git
cd SkilLab
git submodule foreach 'git checkout $(git config -f $toplevel/.gitmodules submodule.$name.branch)'
```

See [INSTALL.md](INSTALL.md) for installation on every OS.

## History

- The standalone SkilLabV1 repo started from root SkilLab's `SkilLabV1` branch (16556a1). The two V1 roots do not sync automatically.
- Each sub-repo's `<RepoName>-V1` branch was created from that repo's main at the time (RAID and Lingo started from stubs). Older `SkilLabV1` branches inside some sub-repos are retained as they were.
- Root `SkilLabV2` started from SkilLabV1 `02343b0`, and each sub-repo's V2 branch started from its V1 head. V2 is now developed independently.
- The style-twin pipeline spans root (capture and modulator), Router (dashboard), hub (custom package), RAID (interview) and Lingo (languages). See [style-twin/README.md](style-twin/README.md).

To clone the standalone V1 root: `git clone --recurse-submodules https://github.com/spiderth0n/SkilLabV1.git`.

V2 development is tracked on the [SkilLabV2 board](https://github.com/users/spiderth0n/projects/4).
