#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

case ${1:-} in
lint|plan|apply|drift) echo "TODO: $1" ;;
*) echo "usage: ci.sh lint|plan|apply|drift" >&2; exit 64 ;;
esac
