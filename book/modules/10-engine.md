---
id: M10
title: Execution engine internals
goal: Read the ansible-core source with confidence.
duration: 90
lab: L10
core_version: "2.22"
---

# Source tree tour

| Package | Content |
|---|---|
| `cli/` | One class for each command |
| `playbook/` | Play, block, task, role: the YAML as objects |
| `vars/`, `inventory/`, `parsing/` | Variables, hosts, YAML and Vault |
| `executor/` | Queue manager, workers, task executor, payload builder |
| `plugins/` | Base classes and built-in plugins |
| `modules/`, `module_utils/` | Code that travels to the target |
| `_internal/` | Private: templating, data tagging, wrappers |

```console
$ python -c 'import ansible; print(ansible.__path__[0])'
```

> **Version:** everything under `_internal` can change in a patch release. Do not import it.

---

# Engine classes

```mermaid
classDiagram
  direction LR
  class PlaybookExecutor {
    +run()
  }
  class TaskQueueManager {
    +run(play)
    +send_callback()
  }
  class PlayIterator {
    +get_next_task()
  }
  class StrategyBase {
    <<abstract>>
    +run()
    #_queue_task()
  }
  class WorkerProcess {
    +run()
  }
  class TaskExecutor {
    +run()
  }
  class ActionBase {
    <<abstract>>
    +run(tmp, task_vars)
    #_execute_module()
  }
  class ConnectionBase {
    +exec_command()
    +put_file()
    +fetch_file()
  }
  class BecomeBase {
    +build_command()
  }
  class CallbackBase
  PlaybookExecutor --> TaskQueueManager
  TaskQueueManager --> PlayIterator
  TaskQueueManager --> StrategyBase : runs
  TaskQueueManager o-- CallbackBase
  StrategyBase --> PlayIterator : asks for tasks
  WorkerProcess <-- StrategyBase : starts
  WorkerProcess --> TaskExecutor
  TaskExecutor --> ActionBase
  ActionBase --> ConnectionBase
  ConnectionBase --> BecomeBase
```

*D10.1. Engine classes. Which object lives in the main process, and which one in a worker?*

<!-- notes: The border is WorkerProcess. Everything on its left lives in the main process for the whole run. Everything on its right is created in a forked child, for one host and one task, and disappears with it. This is why a variable changed inside an action plugin does not survive the task, unless it is part of the result. -->

---

# From play to batches

1. `PlaybookExecutor.run()` loads each playbook, and templates the play
2. `_get_serialized_batches()` splits the hosts according to `serial`
3. For each batch, `TaskQueueManager.run(play)` creates a `PlayIterator`
4. The strategy plugin runs until the iterator has no task left
5. Failed and unreachable hosts are removed before the next batch

Exit codes: 0 success, 1 error, 2 failed hosts, 4 unreachable hosts (6 if both) or a syntax error, 5 bad option, 99 keyboard interrupt, 250 unexpected exception.

---

# State of one host

```mermaid
stateDiagram-v2
  direction LR
  [*] --> SETUP
  SETUP --> VALIDATE: facts gathered
  VALIDATE --> TASKS: play arguments are valid
  TASKS --> RESCUE: failed, rescue exists
  TASKS --> ALWAYS: block done, or failed without rescue
  RESCUE --> ALWAYS
  ALWAYS --> TASKS: next block
  TASKS --> HANDLERS: flush_handlers
  HANDLERS --> TASKS
  ALWAYS --> COMPLETE: failed, or no block left
  COMPLETE --> [*]
```

*D10.4. PlayIterator host states. How does the engine know which task is next for a host?*

<!-- notes: PlayIterator keeps one HostState for each host: the current block, the position in each section, the state above, and the failure flags. Nested blocks give nested states. The strategy asks for the next task of each host, and never looks at the YAML itself. -->

---

# Strategy plugins

| Plugin | Behavior | Use |
|---|---|---|
| `linear` | All hosts finish task N before task N+1 starts | Default, coordinated changes |
| `free` | Each host advances alone | Independent hosts, long tasks |
| `host_pinned` | Like `free`, but a worker keeps its host until the end | Limit the number of hosts in progress |
| `debug` | `linear` with an interactive debugger | Development |

> **Version:** strategy plugins from outside `ansible.builtin` are deprecated. This affects Mitogen: see module M12.

---

# Full call chain

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant S as Strategy
  participant W as WorkerProcess
  participant TE as TaskExecutor
  participant AC as Action plugin
  participant MC as module_common
  participant CN as Connection
  S->>W: fork, with host, task, variables
  W->>TE: run()
  Note over TE: loop items, when, template arguments
  TE->>AC: run(task_vars)
  AC->>MC: modify_module()
  MC-->>AC: AnsiballZ payload
  AC->>CN: exec_command(python, stdin = payload)
  CN-->>AC: rc, stdout, stderr
  AC->>TE: parsed result
  Note over TE: until, changed_when, failed_when
  TE-->>S: result, through the queue
  Note over S: register, notify, facts, callbacks
```

*D10.2. Call chain of one task. Where are `failed_when` and `changed_when` evaluated?*

---

# Processes and queue

```mermaid
flowchart LR
  subgraph main[Main process]
    st[Strategy loop] --> sem{{Free slot<br/>among the forks?}}
    rt[Results thread] --> dq[(Pending results)]
    dq --> st
  end
  sem -->|fork| w1[Worker: web1]
  sem -->|fork| w2[Worker: web2]
  sem -->|fork| w3[Worker: db1]
  w1 & w2 & w3 -->|pickled results, display| q[(FinalQueue)]
  q --> rt
  w1 -.-> ssh1[ssh client]
  w2 -.-> ssh2[ssh client]
```

*D10.3. Process and queue model. What limits the number of parallel tasks?*

<!-- notes: One worker handles one host and one task, then exits. With 100 hosts and forks=5, one task needs 20 rounds. All results come back through one queue to one process, so the main process becomes the bottleneck long before the network, usually at a few hundred forks. -->

---

# AnsiballZ: a module in a box

![Structure of the AnsiballZ payload, from the wrapper script to the ZIP archive and its content](../illustrations/D10.5-ansiballz.svg)

*D10.5. AnsiballZ payload. What travels over SSH for one module?*

<!-- notes: The builder follows the imports of the module and packs only the parts of module_utils that it needs. The wrapper is a Python script with the ZIP archive encoded inside. On the target, Python imports the module directly from the archive: nothing is installed. -->

---

# Open the box

```console
$ export ANSIBLE_KEEP_REMOTE_FILES=1
$ ansible web1 -m ansible.builtin.ping -vvv | grep -o '/home[^ ]*AnsiballZ_ping.py' | tail -1
/home/ansible/.ansible/tmp/ansible-tmp-1798538400.1-77-1234/AnsiballZ_ping.py

web1$ python3 AnsiballZ_ping.py explode     # unpack to ./debug_dir
web1$ vi debug_dir/ansible/modules/ping.py
web1$ python3 AnsiballZ_ping.py execute     # run the modified copy
```

- `debug_dir/args` holds the arguments, in clear text, secrets included
- `KEEP_REMOTE_FILES` turns pipelining off for the run

> **Security:** remove the kept files afterwards. They contain the arguments of each task.

---

# Interpreter discovery

- `auto`: takes the first match in a fixed list, `python3.15` down to `python3.9`, then `/usr/bin/python3`
- The result is cached as the fact `discovered_interpreter_python`
- `auto_silent` does the same without the warning about a future change
- `ansible_python_interpreter` skips the discovery: one round trip less, and no surprise

> **Pitfall:** someone installs `python3.13` next to the system `python3.11`. Discovery picks the new one, which has no `python3-apt` binding. Module respawn repairs this for `apt` and `dnf`, but not for every module. Pin the interpreter on servers.

---

# Temporary files

Without pipelining, each task does this:

1. `mkdir` of `~/.ansible/tmp/ansible-tmp-<time>-<pid>-<random>`, with mode 0700
2. Transfer of the payload with SFTP
3. `chmod u+x`
4. Execution, with `become` if needed
5. `rm -rf` of the directory

With pipelining, Python reads the payload from standard input: steps 1, 2, 3, and 5 disappear. Tasks that transfer a file still need a temporary directory.

---

# `async`

```mermaid
sequenceDiagram
  autonumber
  participant C as Control node
  participant W as async_wrapper on the target
  participant M as Module
  C->>W: start, job id, time limit
  Note over W: detach from the SSH session
  W-->>C: ansible_job_id, started
  W->>M: run
  loop every poll seconds
    C->>W: async_status reads the job file
    W-->>C: finished = false
  end
  M-->>W: JSON result, written to ~/.ansible_async/jid
  C->>W: async_status
  W-->>C: finished = true, result
```

*D10.6. Async lifecycle. What survives if the SSH connection is lost during the job?*

<!-- notes: The job survives, because the wrapper is detached from the session. With poll set to 0, the task ends at once and you must call async_status yourself. The job file stays in the async directory until you call async_status with mode: cleanup. -->

---

# Start many jobs, collect later

```yaml
- name: Start the long backup
  ansible.builtin.command: /opt/backup/run --full
  async: 3600
  poll: 0
  register: backup_job
  changed_when: true

- name: Collect the result
  ansible.builtin.async_status:
    jid: "{{ backup_job.ansible_job_id }}"
  register: backup
  until: backup.finished
  retries: 120
  delay: 30
```

`async_status` must use the same `become` user as the task that started the job: the job file is in the home directory of that user.

---

# The module protocol

- **Input:** JSON arguments, inside the payload
- **Output:** one JSON document on standard output
- **Reserved keys:** `changed`, `failed`, `msg`, `rc`, `diff`, `invocation`, `warnings`, `ansible_facts`
- Text before the JSON gives a warning; no JSON gives `MODULE FAILURE`

> **Version:** since 2.19, the wrapper catches unhandled exceptions and returns them as a normal result. A `try` around the whole module only hides the traceback.

---

# Data tagging on the wire

- Each value can carry tags: origin, trust, deprecation
- Tags survive serialization between the worker and the main process
- Results of a module arrive **without** the trust tag
- A module can tag a return value as deprecated: the user sees a warning only when a playbook **reads** that value
- Error messages show file, line, and column, because the origin travels with the value

```text
Error while resolving value for 'msg': 'app_prot' is undefined
Origin: /course/site.yml:12:14
```

---

# Debug tools

| Tool | Shows |
|---|---|
| `-vvv` | Remote commands |
| `ANSIBLE_DEBUG=1` | Engine decisions: very long output |
| `ANSIBLE_DISPLAY_TRACEBACK=error` | Tracebacks, including the ones from modules |
| `strategy: debug`, `debugger: on_failed` | Interactive debugger on a failed task |
| `py-spy dump --pid` | What a blocked control process is doing |
| `strace -f -e trace=process` | Processes that a task starts |

> **Lab L10.** Extract an AnsiballZ payload on a target, modify it, and run it by hand.
