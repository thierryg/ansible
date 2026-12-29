#!/bin/sh
# Test levels 3 to 22: each one must win against the level just below.
set -eu
cd "$(dirname "$0")"
cache=$(mktemp -d)
trap 'rm -rf "$cache"' EXIT
export ANSIBLE_CACHE_PLUGIN=ansible.builtin.jsonfile ANSIBLE_CACHE_PLUGIN_CONNECTION="$cache"
export ANSIBLE_INVENTORY=inventory ANSIBLE_ROLES_PATH=roles ANSIBLE_INJECT_FACT_VARS=True
ansible-playbook cache.yml
ansible-playbook site.yml -e beats_22=22 </dev/null
