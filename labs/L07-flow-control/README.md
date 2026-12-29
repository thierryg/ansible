# L07. Changes that undo themselves

**Module:** M07. **Time:** 35 min.

## Goal

Apply a faulty nftables policy that rolls itself back when connectivity is lost, and a faulty release that rolls back too.

## Part 1: deployment with rollback

`make lab-reset LAB=07` installs two releases on `web1`, in `/opt/app/releases`. Release `2.0.0` fails its health check.

1. Complete `start/deploy.yml`: switch the link `/opt/app/current`, check, and roll back in `rescue`.
2. The playbook must end with an **error** after the rollback, so that a pipeline sees the failure.

## Part 2: commit-confirm

1. Write `start/firewall.yml` for `web1`. The order matters:
   save the ruleset, arm the rollback with `systemd-run`, load, reset the connection, test, cancel, persist.
2. Apply `faulty.nft`, which blocks SSH. Wait, and check that you can connect again.
3. Apply `good.nft`.

> The container network uses its own `nat` table. Work in your own table, `inet lab`, and never use `flush ruleset` here.

## Check

```console
$ make lab-verify LAB=07
```

## Questions

1. What happens if you forget `meta: reset_connection`?
2. Why must the rollback be armed **before** the change, and on the target?
