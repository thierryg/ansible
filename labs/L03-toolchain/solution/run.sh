#!/bin/sh
set -eu
. ../environment.sh
ansible-config dump --only-changed
