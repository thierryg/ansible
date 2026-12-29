---
id: M08
title: Role design
goal: Treat a role as a component with a public API.
duration: 75
lab: L08
core_version: "2.22"
---

# Directory structure

| Path | Content | Loaded |
|---|---|---|
| `defaults/main.yml` | Public variables and their defaults | Always, lowest precedence |
| `vars/main.yml` | Internal constants | Always, high precedence |
| `meta/argument_specs.yml` | Typed interface | Before the first task |
| `meta/main.yml` | Dependencies, supported platforms | When the role is loaded |
| `tasks/main.yml` | Entry point | Always |
| `handlers/main.yml` | Handlers | Always |
| `templates/`, `files/` | Found without a path by `template` and `copy` | On use |

`ansible-galaxy role init name` creates the skeleton. Delete the directories that you do not use.

---

# The role as a component

```mermaid
classDiagram
  direction LR
  class ssh_server["Role: ssh_server"] {
    <<public interface>>
    +ssh_server_port : int
    +ssh_server_allow_groups : list
    +ssh_server_password_auth : bool
    <<internal>>
    -__ssh_server_service : str
    -__ssh_server_config_dir : path
    +main()
    +audit()
  }
  class argument_specs {
    types
    required
    choices
  }
  class handler["Handler: Restart sshd"]
  class dropin["File: sshd_config.d/10-hardening.conf"]
  ssh_server ..> argument_specs : validated by
  ssh_server ..> handler : notifies
  ssh_server ..> dropin : owns
```

*D08.1. A role as a component. What can a user of the role rely on?*

---

# Public and internal variables

```yaml file=examples/collection/ansible_collections/acme/platform/roles/ssh_server/defaults/main.yml
ssh_server_port: 22
ssh_server_allow_groups: []
ssh_server_password_auth: false
ssh_server_max_auth_tries: 3
```

- Prefix public variables with the name of the role: Ansible has one global namespace
- Prefix internal ones with two underscores: `__ssh_server_service`
- A default must be safe: a user who sets nothing gets a secure result
- Never read a variable of another role: take it as a parameter

---

# Typed interface

```yaml file=examples/collection/ansible_collections/acme/platform/roles/ssh_server/meta/argument_specs.yml
argument_specs:
  main:
    short_description: Install and harden the OpenSSH server
    options:
      ssh_server_port:
        description: TCP port of the server.
        type: int
        default: 22
      ssh_server_allow_groups:
        description: Groups that may log in. An empty list allows every group.
        type: list
        elements: str
        default: []
```

- Ansible validates the arguments **before** the first task of the role
- `ansible-doc -t role acme.platform.ssh_server` prints this as documentation
- One entry for each entry point: `main`, `audit`

<!-- notes: The defaults in the specification are documentation only: they set nothing. The real default stays in defaults/main.yml. A test that compares both files avoids a drift between them, and the unit tests of the reference collection contain one. -->

---

# Several platforms

```yaml file=examples/collection/ansible_collections/acme/platform/roles/ssh_server/tasks/main.yml
- name: Load the variables of the platform
  ansible.builtin.include_vars: "{{ lookup('ansible.builtin.first_found', __ssh_server_vars) }}"
  vars:
    __ssh_server_vars:
      files:
        - "{{ ansible_facts['distribution'] }}.yml"
        - "{{ ansible_facts['os_family'] }}.yml"
      paths: [vars]
```

- One file for each family: the tasks stay free of `when: os_family == ...`
- No matching file: the role fails at once, with a clear message
- Restrict what you claim to support to what you test

---

# Load order of `include_role`

```mermaid
sequenceDiagram
  autonumber
  participant P as Play
  participant R as Role loader
  participant V as VariableManager
  P->>R: include_role(name)
  Note over R: read meta/main.yml, load dependencies
  R->>V: defaults and vars
  Note over R: add validation task from argument_specs
  Note over R: load handlers
  R->>P: tasks from tasks/main.yml
  Note over P: run validation, then the tasks
  Note over V: without public: true, defaults and vars<br/>are not visible after the role
```

*D08.2. Load order of a role. When is a wrong argument detected?*

---

# Dependencies or composition

| | `meta/main.yml` dependencies | Composition in a playbook |
|---|---|---|
| Visible | Hidden in the role | In the file you read |
| Order | Before the role | You decide |
| Runs twice | Not by default (`allow_duplicates`) | If you write it twice |
| Test | Pulls everything in | Each role alone |

Prefer composition. Keep dependencies for a role that makes no sense without the other one, or for a role that only holds variables.

---

# Entry points

```yaml
- name: Only report, change nothing
  ansible.builtin.include_role:
    name: acme.platform.ssh_server
    tasks_from: audit
```

- `tasks_from`, `vars_from`, `defaults_from`, `handlers_from` select other files
- `public: true` exposes the variables of the role to the rest of the play
- `rolespec_validate: false` turns the validation off: only to debug

---

# Profiles and roles

```mermaid
flowchart TB
  subgraph pb[Playbook: site.yml]
    p1[Play: gateways]
  end
  subgraph prof[Profiles: your site]
    base[profile_base]
    gw[profile_gateway]
  end
  subgraph roles[Generic roles: reusable]
    ssh[ssh_server]
    ntp[time_sync]
    fw[firewall]
    ng[nginx]
  end
  p1 --> base & gw
  base --> ssh & ntp
  gw --> fw & ng
```

*D08.3. Profile and role layering. Where do the decisions of your site live?*

<!-- notes: A generic role knows how to configure one piece of software. A profile knows what your organization wants. The profile sets the variables and calls the generic roles. Replacing a generic role by a community one then changes one profile, not every playbook. -->

---

# Anti-patterns

- The **god role**: `common` with 40 task files and a `when` on each
- `when` cascades that select the operating system: use one variable file for each family
- **Hidden `become`**: a role that escalates must say so in its documentation
- Global side effects: a role that runs `apt upgrade` or reboots without a parameter
- `set_fact` to pass data to another role
- A wrapper role for each package that only calls `package`

---

# Checklist for a reusable role

1. Does it have an argument specification for each entry point?
2. Does the second run report `changed=0`?
3. Does `--check` work on a fresh host?
4. Does it validate the configuration before it reloads the service?
5. Does it work with its defaults only?
6. Can it undo what it does, or does it say that it cannot?

> **Lab L08.** Refactor a long playbook into an SSH server role with argument specifications.
