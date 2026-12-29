#!/bin/sh
set -eu
umask 077
mkdir -p /tmp/lab11
[ -e /tmp/lab11/ca ] || ssh-keygen -q -t ed25519 -N '' -C lab-user-ca -f /tmp/lab11/ca
[ -e /tmp/lab11/id ] || ssh-keygen -q -t ed25519 -N '' -C automation -f /tmp/lab11/id
ssh-keygen -q -s /tmp/lab11/ca -I "lab11-$(id -un)" -n ansible -V -1m:+15m /tmp/lab11/id.pub
ansible-playbook -i inventory.yml site.yml
