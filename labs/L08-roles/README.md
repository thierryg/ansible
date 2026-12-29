# L08. From a playbook to a role

**Module:** M08. **Time:** 40 min.

## Goal

Refactor a long playbook into an SSH server role with argument specifications.

## Situation

`start/legacy.yml` hardens SSH on Debian with twelve `lineinfile` tasks. It restarts the service on each run, and it does not work on `db1` (Rocky Linux).

## Steps

1. List what is wrong in `legacy.yml`. There are at least eight problems.
2. Create a role `ssh_server`:
   - one template in `/etc/ssh/sshd_config.d/`, with `validate`
   - one variable file for each OS family
   - `defaults/main.yml` and `meta/argument_specs.yml`
   - a handler for the restart
   - a second entry point, `audit`, that changes nothing
3. Call it from `start/site.yml` on `web1` and `db1`.
4. Pass `ssh_server_port: "twenty-two"`. When does the run stop, and with which message?

The reference solution is the role `acme.platform.ssh_server`, in `examples/collection/`.

## Check

```console
$ make lab-verify LAB=08
```
