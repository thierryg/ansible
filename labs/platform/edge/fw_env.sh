#!/bin/sh
# Minimal fw_printenv and fw_setenv on a text file (one name=value per line).
# Real devices use libubootenv: same command names, same arguments.
set -eu
env_file=${FW_ENV_FILE:-/data/uboot.env}
touch "$env_file"
case $(basename "$0") in
  fw_printenv)
    if [ "${1:-}" = "-n" ]; then
      line=$(grep "^$2=" "$env_file") || { echo "## Error: \"$2\" not defined" >&2; exit 1; }
      echo "${line#*=}"
    elif [ $# -eq 0 ]; then
      cat "$env_file"
    else
      grep "^$1=" "$env_file" || { echo "## Error: \"$1\" not defined" >&2; exit 1; }
    fi ;;
  fw_setenv)
    name=$1; shift
    grep -v "^$name=" "$env_file" > "$env_file.new" || true
    [ $# -eq 0 ] || echo "$name=$*" >> "$env_file.new"
    sync
    mv "$env_file.new" "$env_file" ;;
esac
