# L21. Harden, and prove it

**Module:** M21. **Time:** 45 min.

## Goal

Harden a server against a selected list of controls, and produce the reports before and after.

## Situation

`make lab-reset LAB=21` installs `lab-app` on `web1`: a small HTTP service on port 8080, with no protection.

## Steps

1. Complete `start/controls.yml`. Select at least 8 controls for SSH, the firewall, and the service. Each one has an identifier, a command that reads the **effective** state, and the expected result.
2. Complete `start/audit.yml`: it runs each command, and writes `/tmp/lab21/<phase>.json` on the control node.
3. Audit before: `ansible-playbook audit.yml -e phase=before`
4. Complete `start/site.yml`: the SSH role, a table `inet lab` in nftables, and a systemd drop-in for `lab-app`.
5. Audit after, with `-e phase=after`. The service must still answer.
6. Compare: `systemd-analyze security lab-app` before and after.

> Kernel parameters are read-only in a container. Mark such a control as not applicable, with a reason: do not remove it from the list.

## Check

```console
$ make lab-verify LAB=21
```
