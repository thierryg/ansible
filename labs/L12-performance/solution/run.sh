#!/bin/bash
set -eu
export ANSIBLE_CONFIG=$PWD/ansible.cfg
time ansible-playbook -i ../inventory.yml site.yml
