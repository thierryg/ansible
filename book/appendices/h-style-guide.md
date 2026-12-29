---
id: H
title: Style guide
---

# Naming

| Object | Rule | Example |
|---|---|---|
| Role | Lower case, underscore, a noun | `ssh_server` |
| Role variable | Prefix with the name of the role | `ssh_server_port` |
| Internal variable | Two underscores first | `__ssh_server_package` |
| Group | What the hosts are, not who owns them | `web`, `site_lyon`, `env_prod` |
| Task | A state, or an action; starts with an upper-case letter | `Nginx is running` |
| Handler | An action | `Reload nginx` |
| Tag | Few, documented, prefixed with the role | `ssh_server_config` |
| Boolean | A positive statement | `ssh_server_x11_forwarding` |
| File | Lower case, `.yml` | `update-node.yml` |

---

# Writing

- Full names always: `ansible.builtin.copy`
- `true` and `false`, never `yes` and `no`
- Quote file modes, versions, and everything that looks like a number and is not one
- Facts from `ansible_facts['...']` only
- `mode`, `owner`, and `group` on each file
- `validate` on each configuration file that has a checker
- `argv` in place of a command line, when a value comes from a variable
- `loop` in place of `with_*`; a module that accepts a list in place of a loop
- `changed_when` on each `command` and `shell`
- A comment says **why**, the name of the task says what

---

# Review checklist

1. Can I run it twice? Does `--check` give a correct prediction?
2. What happens if it stops in the middle? And if it runs on the wrong group?
3. Is each value defined at one place only?
4. Does each new variable have a type and a description in `argument_specs.yml`?
5. Can a secret reach the output, a file, or a command line?
6. Does an outside value reach `shell`, a template, or a host pattern?
7. Is there a test that fails without this change?
8. Is the impact limited: `serial`, `max_fail_percentage`, health check?
9. Does the person on call know how to go back?
