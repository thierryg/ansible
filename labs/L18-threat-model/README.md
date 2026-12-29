# L18. Audit a weak automation repository

**Module:** M18. **Time:** 40 min.

## Goal

Audit a deliberately weak automation repository, and rank the findings.

> Every credential in `weak-repo/` is fake. Do not copy code from it.

## Steps

1. Read `weak-repo/`. Do not run it.
2. In `start/findings.yml`, write the file that contains each problem, relative to `weak-repo/`.
3. Give the three findings that you would fix first, in any order. Use the attack tree of module M18: which ones give an attacker the **whole fleet**, with the least effort?
4. For each of the three, write one sentence: the fix, and how you check it.

| ID | Finding |
|---|---|
| F01 | Host keys are not checked |
| F02 | A secret is in clear text |
| F03 | An untrusted value reaches a shell |
| F04 | A template expression runs a command on the control node |
| F05 | A download is executed without a checksum |
| F06 | A privileged pipeline runs code from a fork |
| F07 | A dependency has no fixed version |
| F08 | A file with a secret is readable by everyone |
| F09 | The account has unlimited `sudo` without a password on all hosts |
| F10 | The log contains a secret |

## Check

```console
$ make lab-verify LAB=18
```
