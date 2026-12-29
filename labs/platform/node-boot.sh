#!/bin/sh
# Entry point of the systemd nodes: wait for the lab keys, then start systemd as PID 1.
set -eu
until [ -e /lab/ready ]; do sleep 0.2; done
mount -o remount,rw /sys/fs/cgroup 2>/dev/null || true
install -m 0600 /lab/hostkey /etc/ssh/ssh_host_ed25519_key
install -m 0644 /lab/hostkey.pub /etc/ssh/ssh_host_ed25519_key.pub
install -d -m 0700 -o ansible -g ansible /home/ansible/.ssh
install -m 0600 -o ansible -g ansible /lab/authorized_keys /home/ansible/.ssh/authorized_keys
rm -f /run/nologin
exec /sbin/init
