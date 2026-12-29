#!/bin/sh
set -eu
ansible-galaxy collection build --force --output-path /tmp/lab09/dist ansible_collections/acme/base
ansible-galaxy collection install --offline --force -p /tmp/lab09/collections /tmp/lab09/dist/acme-base-1.0.0.tar.gz
ANSIBLE_COLLECTIONS_PATH=/tmp/lab09/collections ansible-playbook site.yml
