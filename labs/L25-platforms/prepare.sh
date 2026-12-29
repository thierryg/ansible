#!/bin/sh
set -eu
ansible web1:web2 -b -m ansible.builtin.package -a 'name=nginx-light state=present' >/dev/null
ansible web1:web2 -b -m ansible.builtin.service -a 'name=nginx state=started' >/dev/null
