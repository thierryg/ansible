# L00. Bootstrap and first diagnosis

**Module:** M00. **Time:** 20 min.

## Goal

Start the lab, then find and fix the host that was broken on purpose.

## Steps

1. Start the platform, and prepare the lab:

   ```console
   $ make lab-up
   $ make lab-reset LAB=00
   $ make lab-shell
   ```

2. Test all the Linux hosts: `ansible linux -m ansible.builtin.ping`
3. One host fails. Use the table "Your first diagnosis" of module M00, and find the layer that is broken.
4. Repair the host **from the control node**, with Ansible.

## Hints

- Is it a connection problem? Compare with `ansible <host> -m ansible.builtin.raw -a id`.
- `raw` needs no Python on the target, and accepts `-b`.

## Check

```console
$ make lab-verify LAB=00
```

## Questions

1. Why does `raw` work when `ping` does not?
2. The edge hosts also fail with `ping`. Why is that not a fault?
