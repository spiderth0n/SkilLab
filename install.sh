#!/usr/bin/env sh
# SkilLab one-step install: run from the root of a SkilLab clone.
set -e
cd "$(dirname "$0")"
git submodule update --init --recursive
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -e router -e hub -e test -e skills
echo "SkilLab installed. Next: . .venv/bin/activate && skillab-router route \"Write a cold email to a new sales lead\""
