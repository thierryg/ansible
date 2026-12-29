#!/bin/sh
# "raw" still works: SSH and sudo are fine. The interpreter is not executable.
set -eu
ansible web2 -m ansible.builtin.raw -a 'ls -l /usr/bin/python3.11'
ansible web2 -b -m ansible.builtin.raw -a 'chmod 0755 /usr/bin/python3.11'
ansible linux -m ansible.builtin.ping
