# L15. Test a role on two distributions

**Module:** M15. **Time:** 45 min.

## Goal

Test the SSH role on Debian and on a RHEL-compatible system, with an idempotence check.

Molecule uses `web3` (Debian) and `db1` (Rocky Linux): the platform already runs them, so the scenario has no `create` and no `destroy` step.

## Steps

1. Complete `start/molecule/default/molecule.yml`: inventory, and the sequence `syntax`, `converge`, `idempotence`, `verify`.
2. Write `converge.yml`. It applies `acme.platform.ssh_server`, with `ssh_server_allow_groups: [ansible]`.
3. Write `verify.yml`. Test the **behavior**: the server refuses a password. Do not read the file that the role wrote.
4. Run `molecule test` in `start/`.
5. Prove that your test can fail: converge with `ssh_server_password_auth: true`, then run `molecule verify`.

## Check

It runs your scenario, then breaks the role on purpose. Your test must detect it.

```console
$ make lab-verify LAB=15
```
