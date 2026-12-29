#!/bin/sh
set -eu
ANSIBLE_KEEP_REMOTE_FILES=1 ANSIBLE_PIPELINING=0 ansible web1 -m ansible.builtin.ping
ssh ansible@web1 sh -eu <<'REMOTE'
cd "$(dirname "$(ls -t ~/.ansible/tmp/*/AnsiballZ_ping.py | head -1)")"
python3 AnsiballZ_ping.py explode
find debug_dir -name '*.py' | sort | head -8
sed -i "s/default='pong'/default='payload modified'/" debug_dir/ansible/modules/ping.py
python3 AnsiballZ_ping.py execute > /tmp/lab10-result.json
rm -rf ~/.ansible/tmp/*
REMOTE
