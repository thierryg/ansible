# L02. Follow one task on the wire

**Module:** M02. **Time:** 15 min.

## Goal

Run one task with full verbosity, and match each log line to a step of diagram D02.3.

## Steps

1. Run the same task twice, and compare the number of `SSH: EXEC` lines:

   ```console
   $ ansible web1 -m ansible.builtin.ping -vvvv | grep -c 'SSH: EXEC'
   $ ANSIBLE_PIPELINING=0 ansible web1 -m ansible.builtin.ping -vvvv | grep -c 'SSH: EXEC'
   ```

2. Read the second log. Find the creation of the temporary directory, the transfer of the payload, its execution, and its removal.
3. Render a template with `-vvv`, and find on which machine the `.j2` file is read.
4. Write your answers in `start/answers.yml`. Use `control` or `managed` for the machine.

## Check

```console
$ make lab-verify LAB=02
```
