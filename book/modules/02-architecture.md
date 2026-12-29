---
id: M02
title: Ansible architecture
goal: Build the mental model that every later module uses.
duration: 60
lab: L02
core_version: "2.22"
---

# Three products, one name

| Name | What it is | Release rhythm |
|---|---|---|
| `ansible-core` | Engine, CLI tools, and the `ansible.builtin` collection | Every 6 months |
| `ansible` (community package) | One `ansible-core` plus about 100 collections | Every 6 months, 15.x now |
| Red Hat Ansible Automation Platform | Supported product: controller, hub, event-driven | Subscription |

- `ansible 15.1` depends on `ansible-core ~= 2.22.1`
- In production, install `ansible-core` and pin only the collections you use

> **Version:** Ansible 2.9 (2019) was the last monolithic release. Collections became the standard in 2.10 (2020).

---

# Vocabulary that must be exact

| Term | Meaning |
|---|---|
| Control node | The machine that runs `ansible-playbook` |
| Managed node | A target. Nothing is installed on it permanently |
| Inventory | Hosts, groups, and their variables |
| Module | Code that runs **on the managed node** and returns JSON |
| Plugin | Code that runs **on the control node** and extends the engine |
| Collection | A versioned package of modules, plugins, roles, and playbooks |

<!-- notes: The split between module and plugin explains many surprises. A lookup reads files on the control node. A template is rendered on the control node. A module sees only its arguments, not your variables. -->

---

# Components

<!-- talk -->

```mermaid
flowchart LR
  subgraph control[Control node]
    play[Playbooks and roles] --> engine[Engine<br/>strategy, workers]
    inv[Inventory plugins] --> engine
    vars[Variables and Vault] --> engine
    engine --> action[Action plugins]
    action --> conn[Connection plugins]
    engine --> cb[Callback plugins]
  end
  subgraph target[Managed node]
    ssh[sshd] --> py[Python process<br/>module]
    py --> os[(Files, packages,<br/>services)]
  end
  conn -->|SSH| ssh
  cb --> out[Screen, logs, SIEM]
```

*D02.1. Components. Which code runs on which side of the SSH connection?*

---

# Modules run there, plugins run here

<!-- talk -->

| Plugin type | Called when | Example |
|---|---|---|
| Inventory | The run starts | `ansible.builtin.constructed` |
| Strategy | A play is scheduled | `linear`, `free` |
| Action | A task starts | `template`, `copy` |
| Lookup, filter, test | An expression is evaluated | `file`, `combine`, `is version` |
| Connection, become, shell | A command goes to the target | `ssh`, `sudo` |
| Callback | An event occurs | `default`, `junit` |

---

# Action plugins: the control-side half

`ansible.builtin.template` needs both sides:

1. The **action plugin** reads the `.j2` file and renders it on the control node
2. It asks the target for the checksum of the current file
3. If they differ, it transfers the rendered file
4. It runs the `copy` **module** on the target to put the file in place

If a module has no action plugin with the same name, the `normal` action plugin runs it.

> **Remember:** the target never sees the template, nor the variables that it uses. It only sees the result.

---

# Playbook object model

```mermaid
classDiagram
  direction LR
  class Playbook
  class Play {
    +hosts
    +strategy
    +serial
    +become
  }
  class Block {
    +block
    +rescue
    +always
  }
  class Task {
    +action
    +args
    +when
    +loop
    +register
  }
  class Handler {
    +listen
  }
  class Role {
    +defaults
    +vars
    +meta
  }
  Playbook "1" *-- "1..*" Play
  Play "1" *-- "0..*" Role
  Play "1" *-- "0..*" Block
  Play "1" *-- "0..*" Handler
  Role "1" *-- "0..*" Block
  Block "1" *-- "1..*" Task
  Block "1" o-- "0..*" Block : nested
  Task <|-- Handler
```

*D02.2. Playbook object model. What contains what once the YAML is loaded?*

<!-- notes: Every task lives in a block, even when you do not write one: the loader wraps bare tasks in an implicit block. A handler is a task with a different trigger, which is why it accepts the same keywords. -->

---

# An instance of the model

```mermaid
classDiagram
  direction LR
  class site["site.yml : Playbook"]
  class web["Web tier : Play"] {
    hosts = web
    serial = 1
  }
  class implicit["implicit : Block"]
  class t1["Install nginx : Task"] {
    action = package
  }
  class t2["Deploy config : Task"] {
    action = template
    notify = Reload nginx
  }
  class h1["Reload nginx : Handler"] {
    action = service
  }
  site *-- web
  web *-- implicit
  implicit *-- t1
  implicit *-- t2
  web *-- h1
  t2 ..> h1 : notifies
```

*D02.4. Object view of a small `site.yml`. Which objects does the engine create for two tasks?*

---

# Life of a task

<!-- talk -->

1. The strategy picks the next task for each host
2. A worker process is forked for one host and one task
3. Variables are merged, and `when` is evaluated
4. The arguments are templated on the control node
5. The action plugin starts
6. The module and its libraries are packed in one payload
7. The connection plugin sends the payload
8. Python runs the payload, with privileges if `become` is set
9. The module prints JSON, and the worker parses it
10. The strategy applies the result: registers, notifies, calls the callbacks

---

# One task over SSH

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant P as ansible-playbook
  participant W as Worker process
  participant A as Action plugin
  participant C as SSH connection
  participant T as Managed node
  P->>W: Queue task for host
  Note over W: Resolve variables and arguments
  W->>A: Run action
  Note over A: Build AnsiballZ payload
  A->>C: Send payload
  C->>T: Python process over SSH
  Note over T: Compare current and desired state
  T-->>C: JSON result on stdout
  C-->>A: rc, stdout, stderr
  A-->>W: Parsed result
  W-->>P: ok, changed, failed, or unreachable
```

*D02.3. One task over SSH. How many processes take part in one task on one host?*

<!-- notes: The answer is at least four: the main process, the worker, the ssh client, and Python on the target. The SSH client may reuse a master connection, which module M11 explains. After the result arrives, the main process notifies the handlers and calls the callbacks. -->

---

# See it live

```console
$ ansible web1 -m ansible.builtin.ping -vvv
<web1> ESTABLISH SSH CONNECTION FOR USER: ansible
<web1> SSH: EXEC ssh -o ControlMaster=auto ... web1 '/bin/sh -c "..."'
...
web1 | SUCCESS => {
```

| Option | Adds |
|---|---|
| `-v` | Task results |
| `-vv` | File and line of each task |
| `-vvv` | Connection details, each remote command |
| `-vvvv` | Debug output of the SSH client |

> **Lab L02.** Run one task with `-vvvv` and match each log line to a step of D02.3.

---

# Fully qualified collection names

`ansible.builtin.copy` = namespace `ansible`, collection `builtin`, content `copy`

- A short name such as `copy` goes through a search, so another file can shadow it
- `library/copy.py` next to the playbook wins over the short name `copy`
- `ansible.builtin.copy` always means the module shipped with `ansible-core`

> **Security:** short names make the meaning of a playbook depend on the directory it runs from. Use FQCNs everywhere: `ansible-lint` enforces this with the `fqcn` rule.

---

# Agentless does not mean dependency-free

| Target | Needs |
|---|---|
| Linux, BSD | SSH server, Python 3.9 or later, a shell, a writable temporary directory |
| Windows | PowerShell 5.1 or later, through PSRP, WinRM, or SSH |
| Network device | SSH or an HTTP API: the modules run on the control node |
| Embedded Linux | SSH and a shell, with `raw` or a static binary module |

> **Version:** `ansible-core` 2.22 supports Python 3.9 to 3.15 on targets. The RHEL 8 platform Python (3.6) is out of range since 2.17.

---

# Trust boundaries

- The control node trusts the **repository**: it runs its code as the current user
- The target trusts the **control node**: it runs its payload, often as root
- The control node must **not** trust the target: facts and results are untrusted data

| Data | Direction | Trusted? |
|---|---|---|
| Playbook, role, plugin | Git to control node | Yes: it must be reviewed |
| Module payload | Control node to target | Yes, by the target |
| Facts, results | Target to control node | No |

<!-- notes: Module M18 turns this table into a data flow diagram and an attack tree. Since ansible-core 2.19, strings that come back from a target are not eligible for templating, because only strings from trusted sources are rendered. -->
