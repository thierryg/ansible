# L16. Pipeline with approval and drift report

**Module:** M16. **Time:** 45 min.

## Goal

Build a pipeline with a manual approval gate and a nightly drift report.

The logic is in one script, `ci.sh`, that also runs on your machine. The CI files only call it. The lab runs the script: no GitLab or GitHub server is needed.

## Steps

1. Complete `start/ci.sh`:

   | Stage | Does | Fails when |
   |---|---|---|
   | `lint` | `yamllint`, `ansible-lint`, syntax check | Any finding |
   | `plan` | `--check --diff`, saves the output | The playbook fails |
   | `apply` | Runs, then runs again | The second run changes something |
   | `drift` | `--check` with JSON output | A task would change something: exit code 2 |

2. Change `/etc/app/app.conf` on `web2` by hand, then run `./ci.sh drift`.
3. Write `.gitlab-ci.yml` **or** `.github/workflows/deploy.yml`: merge requests get `lint` and `plan`, the main branch gets a manual `apply`, a schedule runs `drift`.
4. Two pipelines start at the same time. Which line of your file prevents two applies in parallel?

## Check

```console
$ make lab-verify LAB=16
```
