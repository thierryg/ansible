#!/bin/sh
# Both faulty changes must fail, and leave the host in its previous state.
set -eu
# must_fail CODE COMMAND...: the command must end with this exact code.
must_fail() { expected=$1; shift; rc=0; "$@" || rc=$?; [ "$rc" -eq "$expected" ]; }
echo "--- faulty release: must fail"
must_fail 2 ansible-playbook deploy.yml
echo "--- faulty ruleset: must fail, then roll back"
must_fail 2 ansible-playbook firewall.yml -e ruleset=faulty.nft
echo "--- wait for the rollback on the target"
sleep 8
ansible web1 -m ansible.builtin.ping
echo "--- good ruleset"
ansible-playbook firewall.yml
