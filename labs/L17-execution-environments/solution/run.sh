#!/bin/sh
set -eu
ansible-builder create --output-filename Containerfile -c /tmp/lab17/context
grep -n '^FROM' /tmp/lab17/context/Containerfile
