# L12. Measure, change one thing, measure again

**Module:** M12. **Time:** 40 min.

## Goal

Profile a slow playbook on 20 hosts, apply one change at a time, and record each gain.

The 20 hosts are aliases of `web1`, `web2`, and `web3`: the control node does the same work as with 20 real machines.

## Steps

1. Measure the reference:

   ```console
   $ cd /course/labs/L12-performance/start
   $ export ANSIBLE_CONFIG=$PWD/ansible.cfg ANSIBLE_CALLBACKS_ENABLED=ansible.posix.profile_tasks
   $ time ansible-playbook -i ../inventory.yml site.yml
   ```

2. Apply **one** change at a time in `start/`, and complete this table:

   | Change | Total time | Gain |
   |---|---|---|
   | None | | |
   | `forks` | | |
   | Pipelining | | |
   | No facts, or a subset | | |
   | One task instead of a loop | | |
   | `async` for the long job | | |

3. The resulting files must stay the same.

## Check

The time must be less than 60% of the reference:

```console
$ make lab-verify LAB=12
```
