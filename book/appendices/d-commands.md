---
id: D
title: Command reference
---

# Run

| Command | Purpose |
|---|---|
| `ansible-playbook -i inv site.yml` | Run a playbook |
| `--check --diff` | Predict the changes, and show them |
| `--limit 'web:!web3'`, `--limit @site.retry` | Reduce the hosts |
| `--tags a,b`, `--skip-tags c` | Reduce the tasks |
| `--list-hosts`, `--list-tasks`, `--list-tags` | Show, do not run |
| `--syntax-check` | Parse only |
| `--start-at-task 'Name'`, `--step` | Continue, or confirm each task |
| `-e key=value`, `-e @file.yml`, `-e '{"n": 1}'` | Extra variables |
| `-f 50` | Number of forks |
| `-b -K` | Escalate, ask for the password |
| `-v` to `-vvvv` | Results, input, connection, SSH |
| `ansible web -m ansible.builtin.ping` | One ad hoc task |
| `ansible-console web` | Interactive ad hoc session |
| `ansible-pull -U URL -C main` | Run on the host itself |

---

# Exit codes

| Exit code | Meaning |
|---|---|
| 0 | Success |
| 1 | Error before or outside the tasks |
| 2 | At least one host failed |
| 4 | At least one host unreachable, or a parser error |
| 5 | Wrong options |
| 99 | Interrupted by the user |
| 250 | Unexpected error |

---

# Inspect

| Command | Purpose |
|---|---|
| `ansible-inventory --graph --vars` | Groups, hosts, and variables |
| `ansible-inventory --host web1` | Merged variables of a host |
| `ansible-config dump --only-changed` | Effective configuration, with sources |
| `ansible-doc ansible.builtin.copy` | Documentation; `-s` for a short example |
| `ansible-doc -t callback -l` | List the plugins of a type |
| `ansible web1 -m ansible.builtin.setup -a 'filter=ansible_dist*'` | Facts |

---

# Protect, test, distribute

| Command | Purpose |
|---|---|
| `ansible-vault create`, `edit`, `view`, `rekey FILE` | Encrypted files |
| `ansible-vault encrypt_string --stdin-name NAME` | One encrypted value |
| `ansible-galaxy collection install -r requirements.yml` | Install the dependencies |
| `ansible-galaxy collection list` | Installed versions |
| `ansible-galaxy collection verify NAME` | Compare the files with the manifest |
| `ansible-galaxy collection init`, `build`, `publish` | Create and distribute |
| `ansible-lint --profile production` | Static analysis |
| `molecule converge`, `verify`, `test` | Test a role |
| `ansible-builder build -t NAME` | Execution environment |
| `ansible-navigator run site.yml --eei NAME` | Run in an execution environment |
| `ansible-sign project gpg-verify .` | Signature of a project |
| `ansible-rulebook --rulebook r.yml -i inv` | Event-driven automation |
