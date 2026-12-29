# L13. A module for the U-Boot environment

**Module:** M13. **Time:** 50 min.

## Goal

Write `uboot_env`, which manages U-Boot environment variables, with check mode, diff mode, and unit tests.

`make lab-reset LAB=13` creates an environment on `web1`, in a file instead of a flash memory. `fw_printenv` and `fw_setenv` work as on a real board.

## Steps

1. Read the environment by hand: `ansible web1 -b -m ansible.builtin.command -a fw_printenv`
2. Complete `start/library/uboot_env.py`. Write `plan()` first: it needs no target.
3. Return `changed` from the comparison, and support check mode and diff mode.
4. Write a unit test for `plan()`: a value to change, a value already correct, a variable to delete.
5. Run `start/site.yml` with `--check --diff`, without, then again: the last run reports `changed=0`.
6. What does your module do with the value `"0\nbootcmd=run evil"`?

The reference solution is `acme.platform.uboot_env`, with its tests, in `examples/collection/`.

## Check

```console
$ make lab-verify LAB=13
```
