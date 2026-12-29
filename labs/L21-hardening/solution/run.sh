#!/bin/sh
set -eu
ansible-playbook audit.yml -e phase=before
ansible-playbook site.yml
ansible-playbook audit.yml -e phase=after
for phase in before after; do
  echo "$phase: $(jq -r '[.results[].status] | group_by(.) | map("\(length) \(.[0])") | join(", ")' /tmp/lab21/$phase.json)"
done
ansible web1 -b -m ansible.builtin.command -a 'systemd-analyze security --no-pager lab-app' | tail -1
