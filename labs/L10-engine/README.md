# L10. Open an AnsiballZ payload

**Module:** M10. **Time:** 25 min.

## Goal

Extract an AnsiballZ payload on a target, modify it, and run it by hand.

## Steps

1. Run a module, and keep its files on the target:

   ```console
   $ ANSIBLE_KEEP_REMOTE_FILES=1 ANSIBLE_PIPELINING=0 ansible web1 -m ansible.builtin.ping
   ```

2. Open a shell on `web1`: `ssh ansible@web1`. Find the file `AnsiballZ_ping.py` in `~/.ansible/tmp/`.
3. Extract it with the argument `explode`, and list what the archive contains.
4. In the extracted `ping.py`, change the default answer to `payload modified`.
5. Run the modified code with the argument `execute`, and save the output in `/tmp/lab10-result.json`.
6. Remove the temporary directory. Why must you never leave it on a production host?

## Check

```console
$ make lab-verify LAB=10
```
