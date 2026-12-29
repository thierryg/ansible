# L14. Events for a SIEM, without secrets

**Module:** M14. **Time:** 40 min.

## Goal

Write a callback that emits JSON events to a SIEM without leaking secrets.

## Steps

1. Run the workload with the callback of `start/`, and search for the leaks:

   ```console
   $ cd /course/labs/L14-plugins
   $ export ANSIBLE_CONFIG=$PWD/start/ansible.cfg ACME_SIEM_PATH=/tmp/lab14-events.jsonl
   $ ansible-playbook workload.yml
   $ grep -c hunter2 /tmp/lab14-events.jsonl
   ```

2. `workload.yml` uses one secret in four ways. Which of them reach the file, and why?
3. Fix the callback: report identifiers and states, never the whole result.
4. Add the run identifier and the final summary. Create the file with mode `0600`.

The reference solution is `acme.platform.siem_json`, in `examples/collection/`.

## Check

```console
$ make lab-verify LAB=14
```
