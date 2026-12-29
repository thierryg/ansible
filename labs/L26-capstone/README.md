# L26. Capstone: a secure device-management platform

**Module:** M26. **Time:** 105 min, in pairs.

## Goal

Deploy and operate a small device-management platform, and defend your decisions.

| Element | Lab host | Requirements |
|---|---|---|
| Two gateways | `web1`, `web2` | nginx on port 80, hardened SSH, updated one at a time |
| Database | `db1` | PostgreSQL, one account for the application, no password in Git |
| Monitoring | `lb1` | Checks the gateways each minute, writes `/var/lib/fleet/status.json` |
| Three devices | `edge1` to `edge3` | No Python. Release `2.0.0`, rollback demonstrated with `2.1.0` |

## Acceptance criteria

| Criterion | Weight |
|---|---|
| Inventory and collection: no duplicated data, typed role interfaces | 20% |
| `site.yml`: the second run reports `changed=0` | 20% |
| `ansible-lint` passes with the `production` profile | 20% |
| Security: no secret in clear text, hardened SSH, signed bundles | 20% |
| Operations: rolling update of the gateways, rollback of a device | 20% |

## Start

1. Work in `start/`. Reuse your files from the labs L05, L08, L13, L16, L19, L21, and L23.
2. `make lab-reset LAB=26` prepares the signed bundles of L23 in `/tmp/lab23/`.
3. Create the database password on the control node, in `/tmp/lab26/`. Do not write it in the repository.
4. Agree on the group names first: `gateways`, `databases`, `monitoring`, `edge`.

## Check

It tests the technical criteria. The trainer grades the design and the defense.

```console
$ make lab-verify LAB=26
```
