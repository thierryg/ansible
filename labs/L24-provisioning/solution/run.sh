#!/bin/sh
set -eu
rm -rf /tmp/lab24
cp -r ../project /tmp/lab24
tofu -chdir=/tmp/lab24 init -no-color
tofu -chdir=/tmp/lab24 apply -auto-approve -no-color
ansible-playbook -i inventory site.yml
tofu -chdir=/tmp/lab24 apply -auto-approve -no-color -var web_count=3
ansible-playbook -i inventory site.yml
