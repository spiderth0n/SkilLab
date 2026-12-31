#!/usr/bin/env sh
# SkilLabV1 one-step install: run from the root of a SkilLabV1 clone.
# Installs the V1 submodules pinned by this repo. SkilLab remains the stable project.
set -e
cd "$(dirname "$0")"
git submodule update --init --recursive
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -e router -e hub -e test -e lingo
# skills/ is data plus its dependencies (pyyaml, jsonschema); don't install it as a package, which would write skills/*.egg-info
pip install -q $(python3 -c "import tomllib; print(' '.join(tomllib.load(open('skills/pyproject.toml','rb'))['project'].get('dependencies', [])))")
pip install -q pytest  # so the router, hub and test suites run straight after install
rm -rf skills/*.egg-info
echo "SkilLabV1 installed. Next: . .venv/bin/activate && skillab-router route \"Write a cold email to a new sales lead\""
