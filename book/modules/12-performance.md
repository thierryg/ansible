---
id: M12
title: Performance and scale
goal: Measure first, then optimize.
duration: 75
lab: L12
core_version: "2.22"
---

# Where the time goes

![Bars that split the time of one small task into SSH setup, transfers, Python start, module work, and result processing, for three configurations](../illustrations/D12.1-task-time.svg)

*D12.1. Order of magnitude of one small task at 20 ms of network latency. Which part does pipelining remove?*

<!-- notes: These are orders of magnitude, not a benchmark: measure your own network in lab L12. The useful observation is the ratio. For a file task, the real work takes a few milliseconds, and everything else is overhead. This is why one task that handles 50 files beats 50 tasks. -->

---

# Profile before you change anything

<!-- talk -->

```ini
[defaults]
callbacks_enabled = ansible.posix.timer, ansible.posix.profile_tasks, ansible.posix.profile_roles
```

```console
$ ANSIBLE_CALLBACKS_ENABLED=ansible.posix.profile_tasks ansible-playbook site.yml
...
Install packages ------------------------------------------- 48.12s
Gathering Facts --------------------------------------------- 6.40s
```

- Measure twice: the first run changes things, the second only checks
- Total of one task = slowest host × number of rounds (hosts ÷ forks)

---

# The four cheap settings

<!-- talk -->

| Setting | Default | Try | Effect |
|---|---|---|---|
| `pipelining` | `False` | `True` | Fewer round trips for each task |
| `forks` | 5 | 20 to 100 | More hosts in parallel |
| `ControlPersist` | 60 s | 60 s to 30 min | No new handshake |
| `gathering` | `implicit` | `smart`, or off | Facts once for each host |

These need no change in the playbooks. Do them first, one at a time, and record each gain.

---

# The cost of facts

- A full `setup` takes one to several seconds, more on hosts with many disks or interfaces
- `gather_facts: false` when the play uses no fact
- `gather_subset: [min, network]` when it uses a few

```ini
[defaults]
gathering = smart
fact_caching = ansible.builtin.jsonfile
fact_caching_connection = ~/.cache/ansible/facts
fact_caching_timeout = 7200
```

> **Security:** a fact cache holds network and hardware details of the fleet, and any secret that a custom fact exposes. Give it mode 0700. A cache shared by several people is also a way to inject false facts.

---

# Tuning decision tree

```mermaid
flowchart TD
  a([Slow run]) --> b{{profile_tasks:<br/>one slow task,<br/>or all of them?}}
  b -->|all| c{{Pipelining and<br/>multiplexing on?}}
  c -->|no| c1[Turn them on]
  c -->|yes| d{{More hosts than forks?}}
  d -->|yes| d1[Raise forks,<br/>watch CPU and memory]
  d -->|no| d2[Fewer, larger tasks]
  b -->|one| e{{A loop?}}
  e -->|yes| e1[List argument,<br/>template, synchronize]
  e -->|no| f{{Slow on one host?}}
  f -->|yes| f1[Fix the host,<br/>or strategy: free]
  f -->|no| f2[async, or do the work<br/>before the maintenance window]
```

*D12.3. Tuning decision tree. What do you change first?*

---

# Remove the loops

```yaml
# 40 items: 40 connections, 40 package transactions
- ansible.builtin.package:
    name: "{{ item }}"
  loop: "{{ packages }}"

# One transaction
- ansible.builtin.package:
    name: "{{ packages }}"
```

| Instead of | Use |
|---|---|
| `copy` in a loop over 200 files | `ansible.posix.synchronize`, `unarchive`, or a package |
| Ten `lineinfile` on one file | One `template` |
| `command: sysctl -w` in a loop | One file in `/etc/sysctl.d/`, one handler |

---

# `linear` and `free`

![Two timelines of three hosts that run three tasks: with linear every host waits for the slowest, with free each host advances alone](../illustrations/D12.2-strategies.svg)

*D12.2. `linear` and `free` timelines. Which hosts wait, and for how long?*

<!-- notes: With linear, one slow host slows down everybody at each task. With free, it only delays itself. The price is that you lose the coordination: a task on web1 can no longer assume that db1 has finished the previous one. -->

---

# Long work

- `async` with `poll: 0` starts the job on all hosts, and `async_status` collects the results
- With `poll` above 0, `async` only protects against a connection timeout: it saves no time
- `throttle: 2` protects a shared service, for example a license server or a package mirror
- Download before the maintenance window: `apt: download_only`, `dnf: download_only: true`

---

# Size the control node

| Resource | Rule of thumb |
|---|---|
| Memory | 50 to 100 MB for each fork, more with large `hostvars` |
| CPU | 1 core for 10 to 20 forks: templating is CPU-bound |
| File descriptors | A few for each fork: raise `ulimit -n` above 200 forks |
| `MaxStartups` on a bastion | Default `10:30:100` drops connections when many forks arrive at once |

Beyond a few hundred forks, the main process is the limit. Run several `ansible-playbook` processes on parts of the inventory.

<!-- notes: These values are starting points for a first estimate. Measure with your own inventory: the size of the variables of each host changes the result more than the number of hosts. -->

---

# Scale out

| Method | Principle | Cost |
|---|---|---|
| Shards | `--limit 'web[0:499]'` in parallel CI jobs | You merge the reports |
| `ansible-pull` | Each host runs its own playbook from Git | No central view, credentials for Git on each host |
| Automation mesh | Execution nodes near the targets | An automation platform (M25) |

`ansible-pull` scales to any number of hosts, because the control node disappears. Sign the commits: `--verify-commit`.

---

# Third-party accelerators

Mitogen keeps a Python interpreter alive on the target and sends code to it. Reported gains go from 1.25 to 7 times.

- It replaces the strategy plugin and patches the internals of the engine
- Strategy plugins from outside `ansible.builtin` are **deprecated**
- Each new `ansible-core` needs a new Mitogen release

> **Remember:** pipelining, multiplexing, and fewer tasks give a large part of the gain without this risk. Use Mitogen only with pinned versions and a tested way back.

> **Lab L12.** Profile a slow playbook on 20 hosts, apply one change at a time, and record each gain.
