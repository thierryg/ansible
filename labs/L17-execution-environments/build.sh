#!/usr/bin/env bash
# Run on the host: create the context on the control node, build the image here, and test it.
set -euo pipefail
work=${1:-start}
image=ansible-course/ee:1
cd "$(dirname "$0")/../platform"
context=$(mktemp -d)
trap 'rm -rf "$context"' EXIT
./lab.sh sync
docker compose --progress quiet exec -T control sh -c "
  rm -rf /tmp/lab17-build && cd /course/labs/L17-execution-environments/$work &&
  ansible-builder create --output-filename Containerfile -c /tmp/lab17-build >&2 &&
  tar -C /tmp/lab17-build -c ." | tar -C "$context" -x
docker build -q -t "$image" -f "$context/Containerfile" "$context"
docker run --rm --network none "$image" ansible --version
docker run --rm --network none "$image" ansible-galaxy collection list
