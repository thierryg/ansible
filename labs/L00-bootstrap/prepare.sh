#!/bin/sh
# Break one host on purpose: the Python interpreter is no longer executable.
set -eu
ansible web2 -b -m ansible.builtin.raw -a 'chmod 0644 /usr/bin/python3.11' >/dev/null
