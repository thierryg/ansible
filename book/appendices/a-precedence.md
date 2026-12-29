---
id: A
title: Variable precedence
---

# The ordered list

From the weakest to the strongest. `examples/precedence/run.sh` tests that each level from 3 to 22 wins against the level just below, on ansible-core 2.22.1.

| Level | Source | Typical use |
|---|---|---|
| 1 | Command line options that are not variables, such as `-u` | Connection |
| 2 | Role `defaults/main.yml` | **Interface of a role** |
| 3 | Inventory file: variables of a group | Small inventories |
| 4 | Inventory `group_vars/all` | **Values for all hosts** |
| 5 | Playbook `group_vars/all` | Values of one project |
| 6 | Inventory `group_vars/<group>` | **Values of a role, site, or environment** |
| 7 | Playbook `group_vars/<group>` | Values of one project |
| 8 | Inventory file: variables of a host | Addresses |
| 9 | Inventory `host_vars/<host>` | **Exceptions** |
| 10 | Playbook `host_vars/<host>` | Rare |

---

# The ordered list, continued

| Level | Source | Typical use |
|---|---|---|
| 11 | Facts, and `set_fact` with `cacheable` from an earlier run | State of the host |
| 12 | Play `vars` | Constants of a play |
| 13 | Play `vars_prompt` | Interactive runs |
| 14 | Play `vars_files` | Files chosen by the playbook |
| 15 | Role `vars/main.yml` | **Internal constants** of a role |
| 16 | Block `vars` | Local |
| 17 | Task `vars` | Local |
| 18 | `include_vars` | Values by platform |
| 19 | `set_fact` and `register` | Computed values |
| 20 | Parameters of a role: `roles:` and `include_role` | Call of a role |
| 21 | Parameters of `include_tasks` | Call of a file |
| 22 | Extra variables: `-e` | Overrides by a person or a pipeline |

---

# Rules that the list does not show

- Between two groups at the same depth, the alphabetical order decides, and the **last** one wins. `ansible_group_priority` changes this order: set it in the inventory file
- A child group wins against its parent
- `include_vars` and `set_fact` stay for the rest of the run, for this host. Play `vars` end with the play
- Dictionaries are **replaced**, not merged. Use `combine` where a merge is needed
- Connection variables, such as `ansible_user`, win against keywords such as `remote_user`, and against `-u`
- `-e` values given as `key=value` are **strings**. Use JSON for other types: `-e '{"debug": true}'`

> **Remember:** use four levels only: role defaults, `group_vars`, `host_vars`, and extra variables. If you need more, the data model has a problem.

---

# Find where a value comes from

```console
$ ansible-inventory -i inventories/prod --host web1
$ ansible-inventory -i inventories/prod --graph --vars
$ ansible web1 -m ansible.builtin.debug -a "var=ntp_servers"
$ grep -rn "^ntp_servers" inventories group_vars host_vars roles
```

The first two show levels 3 to 10 only. The third one does not know the variables of roles and plays.
