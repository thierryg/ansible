---
id: F
title: "Migration guide, from ansible-core 2.16 to 2.22"
---

# Method

1. Go through **each** version: read its porting guide, and fix the deprecation warnings before the next step
2. Run your tests with the old and the new version at the same time, in two execution environments
3. Compare the results of `--check --diff` on a copy of production
4. Keep the previous execution environment ready for the return

| Version | Control node Python | Target Python | End of life |
|---|---|---|---|
| 2.16 | 3.10 to 3.12 | 2.7, 3.6 to 3.12 | Reached |
| 2.17 | 3.10 or later | 3.7 or later | Reached |
| 2.20 | 3.12 to 3.14 | 3.9 to 3.14 | May 2027 |
| 2.21 | 3.12 to 3.14 | 3.9 to 3.14 | November 2027 |
| 2.22 | 3.13 to 3.15 | 3.9 to 3.15 | May 2028 |

> **Pitfall:** the platform Python of RHEL 8 is 3.6. From 2.17, such a target needs another interpreter: see module M03.

---

# 2.17 to 2.18

| Change | Action |
|---|---|
| 2.17: targets need Python 3.7, the control node 3.10 | List the interpreters of the fleet first |
| 2.17: conditionals that contain a template of untrusted text are refused | Remove `{{ }}` from `when`, `that`, `until`, and `failed_when` |
| 2.18: targets need Python 3.8, the control node 3.11 | Update the control node image, then the targets |

```console
$ ansible all -m ansible.builtin.setup -a 'filter=ansible_python_version'
```

---

# 2.19: the large step

| Change | Effect | Action |
|---|---|---|
| Template trust is inverted | Only text from your playbooks, roles, and inventories is a template | Do not build expressions from data. In a plugin, `ansible.template.trust_as_template()` marks a text that you control |
| Conditionals need a boolean | `when: my_list` fails | `when: my_list \| length > 0` |
| Native types everywhere | `"{{ 1 }}"` is a number | Add `\| string` where text is needed |
| One pass only | An expression that returns an expression is not evaluated again | Simplify |
| `range()` and other lazy objects | Not converted to a list by themselves | `range(3) \| list` |
| `become` timeout | Reported as unreachable, not failed | Check `rescue` and the exit codes |
| `play_hosts` | Deprecated | `ansible_play_batch` |

Start with `ANSIBLE_ALLOW_BROKEN_CONDITIONALS=1` to get warnings in place of errors, fix them, then remove it.

---

# 2.20 to 2.21

| Version | Change | Action |
|---|---|---|
| 2.20 | Control node needs Python 3.12 | New execution environment |
| 2.20 | Facts as top-level variables are deprecated, off by default in 2.24 | `ansible_facts['distribution']`, and set `inject_facts_as_vars = False` now |
| 2.20 | The `smart` transport is removed | `ansible_connection: ssh` |
| 2.20 | Galaxy API v2 is removed | Update private servers |
| 2.21 | `password_hash` uses the C library, not `passlib` | Test the hash types that you use. The same password and salt can give **another** text than before: expect one `changed` for each account |
| 2.21 | A failure deduced from `rc` alone is deprecated | Custom modules: call `fail_json`, or return `failed` |

---

# 2.22

| Change | Action |
|---|---|
| Control node needs Python 3.13 | New execution environment |
| Known secrets are masked as `$REDACTED$` in the output | Add `register_secret` for the ones that Ansible does not know |
| Results keep the real value of `no_log` options | Look for code that **stores** results: callbacks, `copy` of a registered variable |
| `remove_values`, `sanitize_keys`, `heuristic_log_sanitize` are deprecated | Custom modules: use `ansible.module_utils.secrets` |
| A failure deduced from `rc` now warns at run time, removed in 2.24 | Same action as for 2.21 |
| `-o` and the `oneline` callback are deprecated, removed in 2.23 | Use the `json` callback in scripts |

---

# Prepare for 2.23 and 2.24

```console
$ ansible-config dump | grep -i inject
$ ANSIBLE_DEPRECATION_WARNINGS=1 ansible-playbook --check site.yml 2>&1 | grep -A3 DEPRECAT
$ grep -rnE "ansible_(distribution|os_family|hostname|default_ipv4)\b" roles playbooks | grep -v ansible_facts
```

Turn the second command into a CI job that fails: a new warning is then visible on the day it appears, and not two versions later.
