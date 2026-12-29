#!/bin/sh
set -eu
must_fail() { rc=0; "$@" || rc=$?; [ "$rc" -eq 2 ]; }
ansible-playbook site.yml
echo "--- unhealthy release: the first device rolls back"
must_fail ansible-playbook site.yml -e release=2.1.0
echo "--- wrong signature: nothing is written"
must_fail ansible-playbook site.yml -e release=2.2.0
