# L22. Patch a cluster, one node at a time

**Module:** M22. **Time:** 40 min.

## Goal

Patch a three-node cluster. One node fails its health check on purpose, and must come back on the old version.

## Situation

A container has no kernel of its own, so files on `web1`, `web2`, and `web3` simulate the boot loader:

| File | Role |
|---|---|
| `/boot/lab/default` | Version that starts at each boot |
| `/boot/lab/next` | Version for the next boot **only**, like `grub-reboot` |
| `/run/lab-kernel` | Version that runs now |
| `/usr/local/sbin/lab-health VERSION` | Fails if this version does not run, or if the node is unhealthy |

The reboot is real for systemd: the container restarts. On `lb1`, a file `/srv/pool/<node>` means that the node receives traffic.

Version `6.12.57` is bad on `web3`. Do not look for a way to repair it: detect it, and return to `6.12.48`.

## Steps

1. Complete `start/site.yml`. For each node: check that the two others are in the pool, drain, boot the new version once, check, make it the default, put the node back.
2. On failure: reboot (the default is still the old version), check the old version, record the bad one in `/etc/lab-blocked`, put the node back, and end with an **error**.
3. `ansible.builtin.reboot` detects the reboot through the boot identifier of the kernel, which a container shares with its host. Use `boot_time_command: cut -d ' ' -f 22 /proc/1/stat`, and `reboot_command: systemctl reboot` because the containers have no `systemd-logind`.

## Check

```console
$ make lab-verify LAB=22
```

## Question

What happens to `web3` if the control node loses power just after the reboot?
