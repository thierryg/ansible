#!/bin/sh
set -eu
rm -rf /tmp/lab20/project
cp -r ../project /tmp/lab20/project
./sign.sh /tmp/lab20/project
./gate.sh project /tmp/lab20/project
