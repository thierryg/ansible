---
id: M05
title: Playbooks and execution semantics
goal: Know exactly what runs, where, and in which order.
duration: 105
lab: L05
core_version: "2.22"
---

# Anatomy of a play

```yaml
- name: Configure the web servers    # who and how
  hosts: web
  become: true
  serial: 1
  vars:
    app_port: 8080
  tasks:                             # what
    - name: Deploy the site
      ansible.builtin.template:
        src: site.conf.j2
        dest: /etc/nginx/conf.d/site.conf
        mode: "0644"
      notify: Reload nginx
  handlers:                          # reactions
    - name: Reload nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded
```

Read it as: **which hosts**, with **which rights**, with **which data**, **do what**, and **react how**.

---

# Order inside a play

<!-- talk -->

```mermaid
sequenceDiagram
  participant S as Strategy
  participant H as Hosts of the batch
  participant Q as Notified handlers
  S->>H: gather facts
  S->>H: pre_tasks
  S->>Q: flush
  S->>H: roles
  S->>H: tasks
  S->>Q: flush
  S->>H: post_tasks
  S->>Q: flush
  Note over S,Q: with serial, the whole sequence repeats for each batch
```

*D05.1. Play timeline. At which three points do handlers run?*

<!-- notes: The roles section always runs before the tasks section, wherever you write it in the file. To run a role after a task, use import_role or include_role inside tasks. -->

---

# Keywords and arguments

```yaml
- name: Create the service account     # task keyword
  ansible.builtin.user:                # module
    name: app                          # module argument
    system: true
  become: true                         # task keyword
  when: ansible_facts['os_family'] == 'Debian'
```

- Module arguments are indented under the module, and keywords are at the level of `name`
- Keywords such as `become`, `environment`, `tags`, and `when` are inherited: play, block, task
- `when` and `tags` **add up**, and most other keywords are **replaced** by the closest one
- `ansible-doc -t keyword -l` lists all keywords

---

# Result states

```mermaid
stateDiagram-v2
  [*] --> Skipped: when is false
  [*] --> Running
  Running --> Ok: state already correct
  Running --> Changed: state modified
  Running --> Failed: module error
  Running --> Unreachable: connection or become timeout
  Failed --> Ignored: ignore_errors
  Failed --> Rescued: rescue section
  Failed --> Stopped: no more tasks for this host
  Unreachable --> Stopped
  Ignored --> [*]
  Rescued --> [*]
  Ok --> [*]
  Changed --> [*]
```

*D05.2. Task result states. After which states does the host continue?*

<!-- notes: Unreachable is not a kind of failure. A rescue section does not catch it, and ignore_errors does not cover it: use ignore_unreachable. Since 2.19, a become timeout counts as unreachable, no longer as a task failure. -->

---

# Handlers

<!-- talk -->

- A handler runs only if a task reports `changed` and notifies it
- Several notifications trigger **one** execution
- The order follows the **definition** of the handlers, not the notifications
- `listen` lets several handlers subscribe to one topic
- `meta: flush_handlers` runs them now

```yaml file=labs/L05-playbooks/solution/site.yml
handlers:
  - name: Validate nginx
    ansible.builtin.command: nginx -t
    changed_when: false
    listen: nginx configuration changed
  - name: Reload nginx
    ansible.builtin.service:
      name: nginx
      state: reloaded
    listen: nginx configuration changed
```

---

# The lost handler

1. Task 1 changes `nginx.conf` and notifies `Reload nginx`
2. Task 2 fails: the host stops, and the handler does not run
3. You fix task 2 and run again
4. Task 1 reports `ok`: nobody notifies the handler
5. nginx still runs the old configuration

| Solution | Scope |
|---|---|
| `force_handlers: true` | The play: notified handlers run even after a failure |
| `meta: flush_handlers` before the risky task | One point in the play |
| A `rescue` section that flushes | One block |

<!-- notes: This is the most common cause of "it works on the new server but not on the old one". Demonstrate it live: it takes two minutes and nobody forgets it. -->

---

# Batches and failure limits

```yaml
- hosts: web
  serial: [1, "25%", "100%"]
  max_fail_percentage: 10
```

| Keyword | Effect |
|---|---|
| `serial` | Whole play for each batch, in inventory order (see `order`) |
| `max_fail_percentage` | Stop if **more than** this share of the batch fails |
| `any_errors_fatal` | One failed host stops all hosts |
| `throttle` | Limits one task, for example to protect an API |

---

# Rolling batches

![Timeline of ten hosts updated in three batches of one, three, and six hosts](../illustrations/D05.4-serial.svg)

*D05.4. Rolling batches with `serial: [1, 3, 6]`. How many hosts are at risk if batch 1 fails?*

<!-- notes: Only one host. The first batch is a canary: put a real health check at the end of the play, or the canary proves nothing. If all hosts of a batch fail, the play stops before the next batch. -->

---

# Run a task somewhere else

```yaml file=labs/L05-playbooks/solution/site.yml
- name: Wait until the server answers through its own port
  ansible.builtin.uri:
    url: "http://{{ inventory_hostname }}/health"
    status_code: 200
  register: health
  until: health is succeeded
  retries: 10
  delay: 1
  delegate_to: localhost
  become: false
```

- `delegate_to` changes the **connection**, not the variables: `inventory_hostname` is still the original host
- `delegate_facts: true` stores the facts on the delegate
- `run_once: true` runs on the first host of **each batch**, not once for the whole play

---

# Static or dynamic reuse

```mermaid
flowchart TD
  q1{{Does the file name or the<br/>condition depend on a fact<br/>or a registered variable?}}
  q1 -->|yes| inc[include_tasks<br/>include_role]
  q1 -->|no| q2{{Do you loop over it?}}
  q2 -->|yes| inc
  q2 -->|no| imp[import_tasks<br/>import_role]
  inc --> incp[Loaded during the run<br/>tags apply to the include only<br/>handlers visible after it runs]
  imp --> impp[Loaded when the playbook is parsed<br/>tags and when copied to each task<br/>visible in --list-tasks]
```

*D05.3. Static and dynamic reuse. When must you use `include_*`?*

<!-- notes: A condition on an import is copied to every imported task. If one of these tasks changes the variable of the condition, the rest is skipped. A condition on an include is evaluated once. To pass tags to included tasks, use the apply argument. -->

---

# Tags

- `--tags config`, `--skip-tags slow`, `--list-tags`
- `always` runs unless you skip it; `never` runs only when requested
- Tags on a play, a role, or an import reach every task inside

> **Pitfall:** if a playbook works only with a certain combination of tags, it is several playbooks in one file. Every combination that you do not test is broken. Keep a few tags, by phase: `install`, `config`, `verify`.

---

# Check mode and diff mode

```console
$ ansible-playbook site.yml --check --diff --limit web1
```

- Each module decides what it reports: check mode is a **prediction**
- `command` and `shell` are skipped, unless `creates` or `removes` is set
- A task that depends on the result of a skipped task can fail for no real reason
- `check_mode: false` forces a read-only command to run: use it for commands that gather data
- `diff: false` hides the content of a sensitive file

> **Security:** `--diff` prints file content, including secrets rendered by a template.

---

# Core modules

| Need | Module | Note |
|---|---|---|
| Packages | `package`, `apt`, `dnf` | Pass a list, not a loop |
| Files | `copy`, `template`, `file` | Quote the mode: `"0644"` |
| Part of a file | `lineinfile`, `blockinfile` | Last resort: see below |
| Services | `service`, `systemd_service` | `daemon_reload` for a new unit |
| HTTP check | `uri` | Add `until`, `retries`, `delay` |
| Wait | `wait_for`, `wait_for_connection` | Port, file, or pattern in a log |

> **Pitfall:** ten `lineinfile` tasks on one file: nobody knows its final content, and removed lines come back. Manage the whole file with a template, or use a drop-in directory.

---

# `command`, `shell`, `raw`, `script`

| Module | Shell | Python on the target | Use |
|---|---|---|---|
| `command` | No | Yes | Default choice: use `argv` with variables |
| `shell` | Yes | Yes | Pipes and redirections |
| `script` | Yes | No | Copy a local script and run it |
| `raw` | Yes | No | Bootstrap, network devices, embedded targets |

```yaml
- name: Create the database once
  ansible.builtin.command:
    argv: [/opt/app/bin/initdb, --path, "{{ db_path }}"]
    creates: "{{ db_path }}/VERSION"
```

> **Security:** a variable inside `shell` is a command injection unless you filter it with `quote`.

<!-- notes: The command module starts no shell, so it never handles pipes, redirections, or globbing. It does expand environment variables by itself: the option expand_argument_vars is on by default. -->

---

# Health check with `uri` and `wait_for`

```yaml
- name: The port is open
  ansible.builtin.wait_for:
    port: 8080
    timeout: 60

- name: The application answers with the right version
  ansible.builtin.uri:
    url: http://localhost:8080/version
    return_content: true
  register: page
  until: page.status == 200 and page.json.version == app_version
  retries: 30
  delay: 2
```

An open port does not mean that the application is ready. Check a URL that tests its dependencies.

---

# Pitfalls

- Handlers lost after a failure: use `force_handlers` or flush earlier
- `run_once` with `serial`: the task runs once **for each batch**
- `lineinfile` used to manage a whole file
- `ignore_errors: true` on a task whose failure matters
- `state: restarted` in a task: a restart on every run
- An unquoted `mode: 644`: decimal, so the file gets strange permissions

> **Lab L05.** Deploy a reverse proxy and two backends, with a rolling update behind a health check.
