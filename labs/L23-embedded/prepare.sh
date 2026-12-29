#!/bin/sh
# Create the signing key and three releases, then install the public key on the devices.
set -eu
umask 077
mkdir -p /tmp/lab23/work && cd /tmp/lab23
openssl genpkey -algorithm ed25519 -out update.key
openssl pkey -in update.key -pubout -out update.pub
for release in 2.0.0:ok 2.1.0:broken 2.2.0:ok; do
  version=${release%%:*}
  echo "$version" > work/version
  echo "${release##*:}" > work/health
  tar -C work -cf "$version.tar" version health
  openssl pkeyutl -sign -inkey update.key -rawin -in "$version.tar" -out "$version.sig"
done
# A bundle that somebody changed after the signature.
cp 2.0.0.sig 2.2.0.sig
rm -r work
ansible edge -m ansible.builtin.raw -a "echo '$(base64 -w0 update.pub)' | base64 -d > /data/update.pub" >/dev/null
