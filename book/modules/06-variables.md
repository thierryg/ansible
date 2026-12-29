---
id: M06
title: Variables, facts, and Jinja2
goal: Make variable resolution predictable.
duration: 105
lab: L06
core_version: "2.22"
---

# Precedence, simplified

<!-- talk -->

![Stack of variable sources from role defaults at the bottom to extra vars at the top](../illustrations/D06.1-precedence.svg)

*D06.1. Precedence stack. Which source wins when two of them define the same variable?*

<!-- notes: The official list has 22 levels, and appendix A gives all of them. You do not need them if you follow one rule: each variable has one owner. Role defaults hold the default, the inventory holds the value of the site, and extra vars serve for a one-time exception. If you must think about levels 12 to 20, the design is already wrong. -->

---

# One owner for each variable

| Kind of value | Put it in |
|---|---|
| Sensible default of a role | `roles/x/defaults/main.yml` |
| Constant that nobody should change | `roles/x/vars/main.yml` |
| Value for a group of hosts | `group_vars/<group>/main.yml` |
| Value for one host | `host_vars/<host>.yml` |
| Result of a computation | `set_fact`, or `vars` on the task |
| Exception for one run | `--extra-vars` |

> **Pitfall:** a value in `vars/main.yml` of a role beats the inventory. Users of the role then cannot change it without `--extra-vars`.

---

# Two surprises

**Registered variables and facts set by a task beat play and task variables.**

```yaml
- hosts: web1
  vars:
    color: blue
  tasks:
    - ansible.builtin.set_fact:
        color: red
    - ansible.builtin.debug:
        var: color          # red, for the rest of the run
      vars:
        color: green        # does not win
```

**Extra vars beat everything**, including `set_fact` with the same name.

---

# Scope

| Scope | Defined by | Visible |
|---|---|---|
| Global | Configuration, environment, command line | Everywhere |
| Play | `vars`, `vars_files`, `vars_prompt`, role `vars` | The play |
| Host | Inventory, facts, `register`, `set_fact` | All later plays, for this host |
| Task or block | `vars` | That task or block |

- `register` stores a result **even if the task is skipped or fails**
- Another host's variables: `hostvars['db1']['ansible_facts']['default_ipv4']['address']`

---

# Facts

```console
$ ansible web1 -m ansible.builtin.setup -a 'filter=ansible_distribution*'
$ ansible web1 -m ansible.builtin.setup -a 'gather_subset=!all,!min,network'
```

- `setup` runs at the start of each play, unless `gather_facts: false`
- Custom facts: `/etc/ansible/facts.d/*.fact`, INI or JSON, or an executable that prints JSON
- They appear under `ansible_facts['ansible_local']`

> **Version:** facts as top-level variables (`ansible_distribution`) are deprecated since 2.20, and off by default from 2.24. Use `ansible_facts['distribution']`.

---

# Magic variables

| Variable | Content |
|---|---|
| `inventory_hostname` | Name in the inventory, always defined |
| `ansible_facts['hostname']` | Name that the machine gives itself, needs facts |
| `groups`, `group_names` | All groups; groups of this host |
| `hostvars` | Variables of the other hosts |
| `ansible_play_hosts`, `ansible_play_batch` | Hosts still active; hosts of this batch |
| `ansible_check_mode`, `ansible_diff_mode` | Options of the run |

You cannot override them: a value with the same name is ignored.

---

# Evaluation is lazy

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant T as Task executor
  participant V as VariableManager
  participant E as Template engine
  T->>V: get_vars(host, task)
  V-->>T: raw values, templates not rendered
  T->>E: render "{{ app_url }}"
  Note over E: app_url = "https://{{ app_host }}/"
  Note over E: app_host = "{{ inventory_hostname }}.lab"
  E-->>T: "https://web1.lab/"
```

*D06.2. Lazy resolution. When is a variable that refers to another one computed?*

<!-- notes: A variable is a recipe, not a value. It is evaluated each time a task uses it, for the current host. This is why a variable in group_vars can use a fact that does not exist yet when the file is loaded, and why a lookup in a variable can run many times. To freeze a value, use set_fact. -->

---

# Consequences of laziness

- An undefined variable fails at the task that uses it, not where it is defined
- `password: "{{ lookup('ansible.builtin.password', '/dev/null') }}"` gives a **new password on each use**
- `now()` changes from task to task
- An expensive lookup in `group_vars` runs again for each task and host

```yaml
- name: Freeze the release identifier for the whole run
  ansible.builtin.set_fact:
    release_id: "{{ now(utc=true, fmt='%Y%m%dT%H%M%SZ') }}"
  run_once: true
```

With `run_once`, the fact is set on all hosts of the batch.

---

# Filters, tests, lookups

| Type | Syntax | Runs on | Example |
|---|---|---|---|
| Filter | `value \| name` | Control node | `"{{ users \| map(attribute='name') }}"` |
| Test | `value is name` | Control node | `when: result is changed` |
| Lookup | `lookup('name', ...)` | Control node | `lookup('ansible.builtin.file', 'key.pub')` |

> **Remember:** a lookup reads files of the **control node**. To read a file of the target, use `slurp`, `fetch`, or `stat`.

---

# Transform data

```yaml
vars:
  users:
    - {name: alice, state: present, groups: [wheel]}
    - {name: bob, state: absent}
```

| Expression | Result |
|---|---|
| `users \| selectattr('state', 'eq', 'present')` | Entries to create |
| `users \| map(attribute='name') \| list` | `[alice, bob]` |
| `users \| items2dict(key_name='name', value_name='state')` | `{alice: present, bob: absent}` |
| `sysctl \| dict2items` | List with `key` and `value`, ready for `loop` |
| `defaults \| combine(site, recursive=true)` | Merged dictionary |
| `groups['web'] \| map('extract', hostvars, 'ansible_host')` | Addresses of the group |

---

# Missing values

```yaml
- name: Create the account
  ansible.builtin.user:
    name: "{{ item.name }}"
    shell: "{{ item.shell | default('/bin/bash') }}"
    uid: "{{ item.uid | default(omit) }}"
    password: "{{ item.password_hash | mandatory }}"
```

- `default(x)` replaces an **undefined** value; `default(x, true)` also replaces an empty one
- `default(omit)` removes the argument from the call
- `undef(hint='...')` in role defaults forces the user to give a value

> **Version:** since 2.19, `omit` no longer passes through a loop item. Write `item.uid | default(omit)` on the task.

---

# Templates

```jinja file=labs/L06-variables/solution/templates/haproxy.cfg.j2
{% for name, app in applications | dictsort %}
frontend {{ name }}
    bind *:{{ app.port }}
    default_backend {{ name }}

backend {{ name }}
    balance {{ app.balance | default('roundrobin') }}
{%   for host in groups[app.group] | sort %}
    server {{ host }} {{ host }}:{{ app.backend_port }} check
{%   endfor %}

{% endfor %}
```

- Sort every loop: an unstable order gives a false `changed`
- `{%-` and `-%}` remove whitespace; `trim_blocks` is already on
- `{{ ansible_managed }}` in a comment tells people not to edit the file

---

# Validate before you replace

```yaml file=labs/L06-variables/solution/site.yml
- name: Deploy the HAProxy configuration
  ansible.builtin.template:
    src: haproxy.cfg.j2
    dest: /etc/haproxy/haproxy.cfg
    owner: root
    group: haproxy
    mode: "0640"
    validate: haproxy -c -f %s
    backup: true
  notify: Reload HAProxy
```

- `%s` is the path of a temporary copy: the real file changes only if the command returns 0
- Works for `sshd -t -f %s`, `visudo -cf %s`, `nginx -t -c %s`, `nft -c -f %s`

> **Pitfall:** for files that include relative paths, the temporary location changes the meaning. Validate the whole tree in a handler instead.

---

# Conditions must be booleans

```yaml
- when: my_list                    # error since 2.19: not a boolean
- when: my_list | length > 0       # explicit
- when: "{{ enabled }}"            # wrong: no braces in when
- when: enabled | bool             # needed for -e enabled=false (a string)
```

```text
Conditional result was 'localhost' of type 'str', which evaluates to True.
Conditionals must have a boolean result.
```

`ALLOW_BROKEN_CONDITIONALS` turns the error into a warning, for the time of a migration.

---

# Native types

```yaml
- ansible.builtin.set_fact:
    web_port: "{{ 8000 + 80 }}"          # integer 8080
    web_label: "{{ 8000 + 80 }}-tcp"     # text "8080-tcp"
    empty: "{{ none }}"                  # null, not an empty text
```

- A value that is **only** an expression keeps the type of its result. With other text around it, the result is text
- Since 2.19, this is the only mode: `jinja2_native` has no effect any more
- `type_debug` shows the type: `{{ web_port | type_debug }}`
- For deep JSON, `community.general.json_query` applies a JMESPath expression. It needs `jmespath` on the control node. Prefer `selectattr` and `map` for simple cases

---

# Who may write a template?

<!-- talk -->

```mermaid
flowchart LR
  pb[Playbooks, roles,<br/>vars files] -->|tagged trusted| t[(Trusted strings)]
  inv[Built-in inventory plugins] -->|tagged trusted| t
  res[Module results, facts] --> u[(Untrusted strings)]
  look[Lookup results] --> u
  t --> e{{Template engine}}
  u --> e
  e -->|trusted| r[Rendered]
  e -->|untrusted| l[Left as it is:<br/>braces are plain text]
  classDef bad fill:#fbeeed,stroke:#a3261f
  class u,res,look bad
```

*D06.3. Trust propagation. Why does `{{ ... }}` in a fact no longer run?*

<!-- notes: Before 2.19, every string was a template unless something marked it as unsafe, and each forgotten mark was a code execution flaw on the control node. The model is now inverted: a string is rendered only if it comes from a trusted source. A string built by a template never becomes trusted by itself. -->

---

# Template injection: what stays exposed

| Attack | Since 2.19 |
|---|---|
| A target returns `{{ lookup('pipe', 'id') }}` in a fact | Not rendered |
| A template builds another template from results | Not rendered: no multi-pass templating |
| `shell: "ls {{ fact }}"` | **Still a shell injection**: use `quote` or `argv` |
| A fact chooses a file name for `include_tasks` | **Still dangerous**: use a fixed list |
| `-e` values from a web form | **Still dangerous**: validate them first |

> **Security:** tagging protects the template engine, not the shell, the file system, or your logic.

---

# Classes behind the variables

```mermaid
classDiagram
  direction LR
  class VariableManager {
    +get_vars(play, host, task)
    +set_host_facts()
    +set_nonpersistent_facts()
    +extra_vars
  }
  class InventoryManager
  class CacheModule {
    <<fact cache>>
    +get(host)
    +set(host, facts)
  }
  class DataLoader {
    +load_from_file()
    +set_vault_secrets()
  }
  class TemplateEngine {
    +template(value)
    +evaluate_conditional(expr)
  }
  class Tag {
    <<data tag>>
    Origin
    TrustedAsTemplate
    VaultedValue
  }
  VariableManager --> InventoryManager
  VariableManager --> CacheModule
  VariableManager --> DataLoader
  TemplateEngine ..> VariableManager : reads variables
  TemplateEngine ..> Tag : checks
```

*D06.4. Variable classes. Which object merges, and which one renders?*

---

# Pitfalls

- `when: "{{ var }}"`: a template inside an expression
- `-e enabled=false` gives the string `"false"`: use `-e '{"enabled": false}'`
- Unquoted `yes`, `no`, `on`: booleans in YAML 1.1. Country code `NO` becomes `false`
- Unquoted `0644` is an octal number, and `1.10` is the number 1.1
- `hash_behaviour = merge`: changes the behavior of every role
- `inventory_hostname` and `ansible_facts['hostname']` are not the same thing

> **Lab L06.** Predict 12 precedence cases before you run them, then generate a validated HAProxy configuration.
