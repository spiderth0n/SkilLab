# SkilLab V1 branches

Root SkilLab keeps the branch `SkilLabV1`. Each sub-repo has its own `<RepoName>-V1` branch, created from that
repo's main head. Root `SkilLabV1` connects them: `.gitmodules` sets `branch = <RepoName>-V1` for every
submodule, and each submodule pointer is on its V1 head. The older `SkilLabV1` branches in the sub-repos are
kept as they were. Nothing is merged to main.

| Repo | Branch | Base (main head) | Head |
|---|---|---|---|
| [SkilLab](https://github.com/spiderth0n/SkilLab/tree/SkilLabV1) (root) | `SkilLabV1` | 4184537 | see the latest commit on `SkilLabV1` |
| [SkilLab-Router](https://github.com/spiderth0n/SkilLab-Router/tree/SkilLab-Router-V1) | `SkilLab-Router-V1` | cf816a1 | 7056e49 |
| [SkilLab-SKILLS](https://github.com/spiderth0n/SkilLab-SKILLS/tree/SkilLab-SKILLS-V1) | `SkilLab-SKILLS-V1` | b95790f | ac4dcde |
| [SkilLab-hub](https://github.com/spiderth0n/SkilLab-hub/tree/SkilLab-hub-V1) | `SkilLab-hub-V1` | a15b8c8 | 3809d30 |
| [SkilLab-test](https://github.com/spiderth0n/SkilLab-test/tree/SkilLab-test-V1) | `SkilLab-test-V1` | 69fbc6c | 27c4539 |
| [SkilLab-Ved](https://github.com/spiderth0n/SkilLab-Ved/tree/SkilLab-Ved-V1) | `SkilLab-Ved-V1` | 8e3afc9 | 8de1dc6 (not a root submodule) |
| [SkilLab-MalSkill](https://github.com/spiderth0n/SkilLab-MalSkill/tree/SkilLab-MalSkill-V1) | `SkilLab-MalSkill-V1` | 18e1356 | 86f3934 |
| [SkilLab-SupTools](https://github.com/spiderth0n/SkilLab-SupTools/tree/SkilLab-SupTools-V1) | `SkilLab-SupTools-V1` | f487c3c | 90b83c1 (not a root submodule) |
| [SkilLab-Firebox](https://github.com/spiderth0n/SkilLab-Firebox/tree/SkilLab-Firebox-V1) | `SkilLab-Firebox-V1` | 14caf06 | 3584006 |
| [SkilLab-Firecracker](https://github.com/spiderth0n/SkilLab-Firecracker/tree/SkilLab-Firecracker-V1) | `SkilLab-Firecracker-V1` | 9a19835 | e659dd8 |

Style-twin work: capture and modulator in root on `SkilLabV1`, the dashboard step on `SkilLab-Router-V1`, the
custom package flow on `SkilLab-hub-V1`. See [style-twin/README.md](style-twin/README.md).

To clone with the V1 branches: `git clone -b SkilLabV1 --recurse-submodules https://github.com/spiderth0n/SkilLab.git`,
then `git submodule foreach 'git checkout $(git config -f $toplevel/.gitmodules submodule.$name.branch)'`.
