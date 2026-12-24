#!/bin/sh
# Nightly discovery on the VPS, read-only.
# Runs only `discover` (candidate list) and `sweep` (sanity + MalSkill on the library) and writes reports.
# It never pushes, opens pull requests or issues, or imports skills: that stays in GitHub Actions
# (SkilLab-SKILLS .github/workflows/nightly-discovery.yml, 02:00 IST), which uses only its per-run GITHUB_TOKEN.
set -u
pip install -q --no-cache-dir pyyaml jsonschema \
  "skillab-malskill @ https://github.com/spiderth0n/SkilLab-MalSkill/archive/refs/heads/SkilLab-MalSkill-V1.zip" || true
H="${DISCOVERY_HOUR_UTC:-20}"; M="${DISCOVERY_MINUTE:-30}"
while true; do
  now=$(date -u +%s)
  next=$(date -u -d "today ${H}:${M}" +%s)
  [ "$next" -le "$now" ] && next=$(date -u -d "tomorrow ${H}:${M}" +%s)
  sleep $((next - now))
  day=$(date -u +%Y-%m-%d)
  rm -rf /tmp/skills && cp -r /skills-src /tmp/skills && cd /tmp/skills || continue
  {
    echo "# VPS discovery report ${day} (read-only)"
    echo; echo '## Candidates'; echo '```'
    python -m tools.discovery discover 2>&1
    echo '```'; echo; echo '## Full-library sweep'; echo '```'
    python -m tools.discovery sweep 2>&1
    echo '```'
  } > "/reports/discovery-${day}.md"
  echo "discovery report written: /reports/discovery-${day}.md"
  sleep 60
done
