#!/bin/sh
set -eu
./ci.sh lint
./ci.sh plan
./ci.sh apply
./ci.sh drift
