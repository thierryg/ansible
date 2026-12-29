# L06. Precedence and a validated template

**Module:** M06. **Time:** 45 min.

## Goal

Predict 12 precedence cases before you run them, then generate a validated HAProxy configuration.

## Part 1: predict (20 min)

1. Read `precedence.yml`, `group_vars/`, `host_vars/`, and `roles/demo/`. **Do not run the playbook yet.**
2. Write the value that each case prints in `start/answers.yml`.
3. Run it, and explain each difference:

   ```console
   $ cd /course/labs/L06-variables
   $ ansible-playbook -i inventory.yml precedence.yml -e case_12=extra
   ```

## Part 2: generate (25 min)

1. Complete `start/templates/haproxy.cfg.j2`: one frontend and one backend for each entry of `applications`, sorted by name.
2. Deploy it on `lb1` with `validate`, a backup, and a handler.
3. Break the template on purpose. What is in `/etc/haproxy/haproxy.cfg` after the failure?

## Check

```console
$ make lab-verify LAB=06
```
