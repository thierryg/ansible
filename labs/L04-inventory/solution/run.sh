#!/bin/sh
set -eu
ansible-inventory -i inventory --graph
