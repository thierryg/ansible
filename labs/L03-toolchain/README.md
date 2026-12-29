# L03. A pinned environment and its configuration

**Module:** M03. **Time:** 30 min.

## Goal

Pin the toolchain, then find which source set each option that is not at its default value.

## Steps

1. In `start/`, complete `requirements.txt` and `requirements.yml`: exact versions only. Read the installed ones with `pip list` and `ansible-galaxy collection list`.
2. Load the environment of the lab, and read the effective configuration:

   ```console
   $ cd /course/labs/L03-toolchain
   $ . ./environment.sh
   $ ansible-config dump --only-changed
   ```

3. In `start/answers.yml`, give the source of each option: `file`, `env`, or `default`.
4. Remove the environment variable that hides a security problem, and explain the problem.

## Check

```console
$ make lab-verify LAB=03
```

## Questions

1. `ansible.cfg` sets `forks = 30`, but the effective value is 12. Why?
2. What happens if you copy `ansible.cfg` to `/tmp` with mode 1777, and run Ansible there?
