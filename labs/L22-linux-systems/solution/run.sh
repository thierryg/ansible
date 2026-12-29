#!/bin/sh
# web3 must fail: the playbook ends with the exit code 2.
rc=0
ansible-playbook site.yml || rc=$?
[ "$rc" -eq 2 ]
