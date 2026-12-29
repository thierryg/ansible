#!/bin/sh
set -eu
rm -f /tmp/lab14-events.jsonl
ANSIBLE_CONFIG=$PWD/ansible.cfg ACME_SIEM_PATH=/tmp/lab14-events.jsonl ansible-playbook ../workload.yml
cat /tmp/lab14-events.jsonl
