#!/bin/sh
# Create a signing key without a passphrase: for the lab only.
set -eu
umask 077
export GNUPGHOME=/tmp/lab20/gnupg
mkdir -p "$GNUPGHOME"
gpg --batch --quiet --passphrase '' --quick-generate-key 'Lab signing <lab@example.com>' ed25519 sign 30d
gpg --batch --quiet --export | gpg --batch --quiet --no-default-keyring --keyring /tmp/lab20/trusted.kbx --import
