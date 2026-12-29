#!/bin/sh
# Show the evidence behind each answer.
set -eu
with=$(ansible web1 -m ansible.builtin.ping -vvvv | grep -c 'SSH: EXEC')
without=$(ANSIBLE_PIPELINING=0 ansible web1 -m ansible.builtin.ping -vvvv | grep -c 'SSH: EXEC')
echo "SSH commands for one ping: $with with pipelining, $without without"
[ "$with" -lt "$without" ]
