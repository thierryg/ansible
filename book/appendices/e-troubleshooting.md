---
id: E
title: Troubleshooting
---

# Connection

| Symptom | Cause | Diagnosis | Fix |
|---|---|---|---|
| `UNREACHABLE`, `Permission denied (publickey)` | Wrong user or key | `ssh -v user@host` | `ansible_user`, key, certificate dates |
| `Host key verification failed` | New or changed host key | `ssh-keygen -F host` | Check the key by another path, then update `known_hosts` |
| Works with `ssh`, not with Ansible | Other options or an old shared connection | `-vvvv`, copy the `ssh` command | Remove the control socket in `~/.ansible/cp` |
| `Timeout ... waiting for privilege escalation prompt` | `sudo` asks for something else | `ssh host sudo -n true` | `-K`, or the `sudoers` rule |
| `python3: not found` | No Python on the target | `-m ansible.builtin.raw -a 'ls /usr/bin/python3*'` | `raw`, or install Python |
| `SyntaxError` in a module | Python of the target is too old | `ansible-playbook -vvv`, interpreter line | Version table in module M03 |
| Hangs with no message | Interactive command, or a lock | `ps` on the target | Non-interactive option, `timeout` keyword |

---

# Variables and templates

| Symptom | Cause | Diagnosis | Fix |
|---|---|---|---|
| `'x' is undefined` | Name, scope, or wrong group | `ansible-inventory --host` | Appendix A |
| Conditional must be a boolean | Since 2.19, text is not true or false | Print it with `type_debug` | `\| length > 0`, `\| bool`, `is truthy` |
| `{{ ... }}` appears in the result | Text from an untrusted source is not a template | Where does the value come from? | Move the template into your own file |
| `no` becomes `False` | YAML 1.1 boolean | `type_debug` | Quote it: `"no"` |
| `0644` gives wrong permissions | Octal number read as decimal, or the reverse | `ls -l` | Quote it: `"0644"` |
| Value of another host | `hostvars` or `delegate_to` | `debug: var=inventory_hostname` | Module M07 |

---

# Execution

| Symptom | Cause | Diagnosis | Fix |
|---|---|---|---|
| Handler did not run | Task was `ok`, or the play failed before the flush | Recap, order of the tasks | `force_handlers`, `flush_handlers` |
| Always `changed` | `command` with no condition, or two tasks that fight | `--diff`, twice | `creates`, `changed_when` |
| `--check` fails, the run works | A task depends on a result that check mode skips | First failed task | `check_mode: false` on read-only tasks |
| Tag selects nothing | `include_tasks` does not pass its tags to the content | `--list-tasks` | `apply`, or `import_tasks` |
| Works alone, fails with `serial` | `run_once` runs once for **each** batch | `--list-hosts` | Separate play |
| Slower and slower | Large facts or registered results | Memory of the control node | `gather_subset`, no large `register` |

---

# Method

1. **Reduce:** one host, one task, `--limit` and `--start-at-task`
2. **Raise the verbosity** by one level at a time: results, options, connection, SSH
3. **Change one thing** at a time, and write it down
4. **Leave Ansible:** does the same command work with `ssh`, as the same user?
5. **Open the payload:** `ANSIBLE_KEEP_REMOTE_FILES=1`, then `explode` (module M10)
6. **Write the test** that would have found the problem
