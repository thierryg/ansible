# L23. Update devices that have no Python

**Module:** M23. **Time:** 40 min.

## Goal

Update three devices that have no Python, then prove the rollback path with a bad release.

## Situation

`edge1`, `edge2`, and `edge3` are simulated devices: BusyBox, Dropbear, two slots `/slots/a` and `/slots/b`, and a small boot loader.

| Variable of the boot loader | Meaning |
|---|---|
| `active` | Slot to boot: `a` or `b` |
| `upgrade` | 1 while the new slot is on trial |
| `bootcount` | Boots left. At 0, the other slot becomes active again |

- `/run/slot` points to the running slot. It holds `version` and `health`.
- `touch /run/reboot-request` restarts the device. During a trial, a watchdog resets an unhealthy device.
- `make lab-reset LAB=23` creates two signed bundles in `/tmp/lab23/`: `2.0.0` works, `2.1.0` is **unhealthy**. A third one, `2.2.0`, has a wrong signature.

## Steps

1. Read the state of the devices with one `raw` command that prints JSON.
2. Write the update: send, verify the signature **on the device**, write the inactive slot, set the boot loader, restart, check, confirm.
3. Start with one device, then the two others.
4. Install `2.0.0` on all of them. Then try `2.1.0`: the first device must come back on `2.0.0`, and the rollout must stop.
5. Try `2.2.0`: no device may write it.

## Check

```console
$ make lab-verify LAB=23
```
