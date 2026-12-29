#!/bin/sh
# usage: gate.sh project DIRECTORY
#        gate.sh collection FILE SIGNATURE DESTINATION
set -eu
keyring=/tmp/lab20/trusted.kbx
# Verify with an empty GnuPG directory: only the trusted keyring counts.
GNUPGHOME=$(mktemp -d)
export GNUPGHOME
trap 'rm -rf "$GNUPGHOME"' EXIT

case $1 in
project)
  ansible-sign project gpg-verify --keyring "$keyring" "$2"
  ;;
collection)
  # ansible-galaxy checks signatures only for collections from a server. For a file, check the
  # signature of the manifest here. The installation then checks each file against the manifest.
  tar -xzOf "$2" MANIFEST.json | gpg --batch --no-default-keyring --keyring "$keyring" --verify "$3" -
  ansible-galaxy collection install --offline --force -p "$4" "$2"
  ;;
*)
  exit 64
  ;;
esac
