#!/bin/sh
# usage: sign.sh DIRECTORY
set -eu
directory=$1
# Without a terminal, for example in CI, ansible-sign needs GPG_TTY.
GPG_TTY=${GPG_TTY:-none} GNUPGHOME=/tmp/lab20/gnupg ansible-sign project gpg-sign "$directory"
