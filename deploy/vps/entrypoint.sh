#!/bin/sh
# Firebox container start: bridge, egress lockdown (Firebox default), then pyro-server.
# The guest kernel and rootfs are built once into the firebox-data volume (see README.md).
set -eu
bash /opt/firebox/setup-bridge.sh
PORT="${FIREBOX_LOCKDOWN_PORT:-8787}" sh /opt/firebox/firebox-egress.sh
if [ ! -f /opt/pyro/images/vmlinux ] || [ ! -f /opt/pyro/images/minimal/rootfs.ext4 ]; then
  echo "firebox: no guest kernel/rootfs in /opt/pyro/images yet. Build them once:" >&2
  echo "  docker compose --profile firebox exec firebox sh -c 'pyro build-kernel && pyro build-image minimal'" >&2
  exec sleep infinity
fi
mkdir -p /opt/pyro/db /opt/pyro/vms /opt/pyro/snapshots /opt/pyro/workspaces
exec pyro-server --listen :8080 --db /opt/pyro/db/pyro.db --images-dir /opt/pyro/images \
  --state-dir /opt/pyro/vms --snapshot-dir /opt/pyro/snapshots --workspaces-dir /opt/pyro/workspaces \
  --firecracker /usr/bin/firecracker --kernel /opt/pyro/images/vmlinux --rootfs /opt/pyro/images/minimal/rootfs.ext4 \
  --bridge "${FIREBOX_BRIDGE:-fcbr0}"
