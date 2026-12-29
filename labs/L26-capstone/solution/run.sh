#!/bin/sh
# Deploy, then demonstrate the rolling update and the rollback of a device.
set -eu
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
ansible-playbook site.yml
echo "--- rolling update of the gateways"
ansible-playbook site.yml --limit gateways -e gateway_release=1.1.0
ansible-playbook site.yml --limit gateways
echo "--- unhealthy device release: the first device must roll back"
rc=0
ansible-playbook devices.yml -e release=2.1.0 || rc=$?
[ "$rc" -eq 2 ]
