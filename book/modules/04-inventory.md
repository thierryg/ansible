---
id: M04
title: Inventory engineering
goal: Model a real fleet without duplicated data.
duration: 90
lab: L04
core_version: "2.22"
---

# Two static formats

```ini
[web]
web[1:3].example.com http_port=8080

[prod:children]
web
```

```yaml
all:
  children:
    prod:
      children:
        web:
          hosts:
            web[1:3].example.com:
              http_port: 8080
```

- INI is short, but its types are surprising: see the pitfalls of this module
- YAML has explicit types, comments, and nested groups: prefer it
- Two groups always exist: `all`, and `ungrouped`

---

# Design groups on four axes

| Axis | Answers | Example groups |
|---|---|---|
| Function | What does it do? | `web`, `db`, `gateway` |
| Location | Where is it? | `paris`, `rack_12` |
| Environment | How careful must I be? | `prod`, `staging` |
| Hardware | What can it run? | `arm64`, `imx8` |

- A host belongs to one group on each axis
- A variable belongs to **one** axis: `ntp_servers` to location, `http_port` to function
- If two axes define the same variable, the result depends on group order

---

# Group hierarchy

```mermaid
classDiagram
  direction TB
  class all["all : Group"] {
    ntp_servers = [10.0.0.1]
  }
  class prod["prod : Group"] {
    log_level = warning
  }
  class web["web : Group"] {
    http_port = 8080
  }
  class paris["paris : Group"] {
    ntp_servers = [10.1.0.1]
  }
  class web1["web1 : Host"] {
    ansible_host = 10.1.0.11
  }
  all o-- prod
  all o-- paris
  prod o-- web
  web o-- web1
  paris o-- web1
```

*D04.1. Group hierarchy of one host. Which value of `ntp_servers` does `web1` get?*

<!-- notes: The value from paris wins: a child group overrides its parent, and all has the lowest priority. Between paris and web, which are not parent and child, depth decides first. At the same depth, ansible_group_priority decides, and then the alphabetical order: the last name wins. -->

---

# Variables next to the inventory

```text
inventories/
├── prod/
│   ├── hosts.yml
│   ├── group_vars/
│   │   ├── all/main.yml
│   │   └── web/
│   │       ├── main.yml
│   │       └── vault.yml     # encrypted
│   └── host_vars/web1.yml
└── staging/
    ├── hosts.yml
    └── group_vars/...
```

- One directory for each environment: `-i inventories/staging`
- No default inventory points to production
- `group_vars/<group>/` can be a directory: all its files are merged in name order

---

# Host patterns

| Pattern | Selects |
|---|---|
| `web:db` or `web,db` | Union |
| `web:&prod` | Intersection |
| `web:!web3` | Exclusion |
| `~web\d+` | Regular expression |
| `web[0]`, `web[1:]` | Position in the group |

```console
$ ansible-playbook site.yml --limit 'web:&paris:!web3' --list-hosts
$ ansible-playbook site.yml --limit @site.retry
```

> **Remember:** exclusions apply last, wherever you write them. Always run `--list-hosts` before a change that uses a pattern.

---

# Merge order

From the lowest to the highest priority:

1. `all`
2. Parent groups
3. Child groups
4. Groups at the same depth: higher `ansible_group_priority`, then last in alphabetical order
5. Host

- `hash_behaviour = replace` is the default: a dictionary replaces the previous one entirely
- To merge on purpose, write it: `{{ defaults | combine(overrides, recursive=true) }}`

<!-- notes: hash_behaviour=merge changes the meaning of every role and collection, including the ones you did not write. Explicit combine shows the intention where it matters. -->

---

# From sources to one inventory

```mermaid
sequenceDiagram
  autonumber
  participant CLI as ansible-playbook
  participant IM as InventoryManager
  participant PL as Inventory plugin
  participant SRC as File or API
  CLI->>IM: -i hosts.yml -i netbox.yml
  loop each source, in order
    IM->>PL: verify_file(source)
    PL-->>IM: true or false
    IM->>PL: parse(source)
    PL->>SRC: read
    SRC-->>PL: hosts and groups
    PL->>IM: add hosts, groups, variables
  end
  Note over IM: reconcile groups, add all and ungrouped
  IM-->>CLI: host list for each play
```

*D04.2. Inventory loading. Which plugin reads which source, and in which order?*

<!-- notes: The enabled plugins are tried in order for each source: host_list, script, auto, yaml, ini, toml. The first one that accepts and parses the source wins. By default a source that no plugin can parse only gives a warning, and the play then runs on fewer hosts than you expect. Set any_unparsed_is_failed to turn it into an error. -->

---

# Objects behind the inventory

```mermaid
classDiagram
  direction LR
  class InventoryManager {
    +parse_sources()
    +get_hosts(pattern)
    +subset(limit)
  }
  class InventoryData {
    +add_host()
    +add_group()
    +reconcile_inventory()
  }
  class Group {
    +name
    +depth
    +priority
    +vars
  }
  class Host {
    +name
    +vars
    +get_groups()
  }
  class BaseInventoryPlugin {
    <<abstract>>
    +verify_file(path)
    +parse(inventory, loader, path)
  }
  InventoryManager *-- InventoryData
  InventoryManager ..> BaseInventoryPlugin : uses
  InventoryData *-- "0..*" Group
  InventoryData *-- "0..*" Host
  Group "0..*" o-- "0..*" Host
  Group "0..*" o-- "0..*" Group : children
```

*D04.3. Inventory classes. Where is a variable stored: on the host or on the group?*

---

# `constructed`: groups from data

```yaml file=labs/L04-inventory/solution/inventory/30-constructed.yml
plugin: ansible.builtin.constructed
strict: true
compose:
  health_url: "'http://' ~ inventory_hostname ~ '/health'"
groups:
  canary: "'web' in group_names and inventory_hostname is match('.*1$')"
  needs_reboot_window: criticality | default('low') == 'high'
keyed_groups:
  - key: site
    prefix: site
  - key: criticality
    prefix: crit
```

- Runs after the other sources: prefix the files with a number to fix the order
- `strict: true` turns a missing variable into an error
- Each expression sees **one** host: `group_names` exists, `groups` and `hostvars` do not
- Facts are visible only if a fact cache holds them

---

# Dynamic sources

| Source | Plugin |
|---|---|
| AWS, Azure, Google Cloud | `amazon.aws.aws_ec2`, `azure.azcollection.azure_rm`, `google.cloud.gcp_compute` |
| NetBox | `netbox.netbox.nb_inventory` |
| libvirt | `community.libvirt.libvirt` |
| OpenTofu, Terraform | `cloud.terraform.terraform_provider`, or an output file |
| In-house CMDB | Inventory plugin, or a script that prints JSON |

> **Remember:** pick one source of truth for each fact. If NetBox owns the IP addresses, no `host_vars` file repeats them.

---

# An inventory script in 15 lines

```python file=labs/L04-inventory/solution/inventory/20-cmdb.py
def main() -> None:
    records = json.loads(CMDB.read_text(encoding="utf-8"))
    hostvars = {r["name"]: {"site": r["site"], "criticality": r["criticality"]} for r in records}
    print(json.dumps({
        "web": {"hosts": [r["name"] for r in records if r["role"] == "web"]},
        "db": {"hosts": [r["name"] for r in records if r["role"] == "db"]},
        # With _meta, Ansible does not call the script once for each host.
        "_meta": {"hostvars": hostvars},
    }))
```

A plugin is better for shared code: it has documented options, a cache, and `constructed` support. A script is enough for one project.

---

# Cache

```ini
[inventory]
cache = True
cache_plugin = ansible.builtin.jsonfile
cache_connection = ~/.cache/ansible/inventory
cache_timeout = 600
```

- Only plugins that support caching use these options
- `--flush-cache` clears the **fact** cache, and also refreshes the inventory cache
- A stale cache sends changes to a host that no longer has the same role

> **Pitfall:** caching a cloud inventory for a day, and patching machines whose addresses now belong to someone else.

---

# In-memory inventory

```yaml
- name: Wait for the new machine, then configure it
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Add the new machine to a group
      ansible.builtin.add_host:
        name: "{{ new_ip }}"
        groups: just_created

- name: Configure the new machine
  hosts: just_created
```

- `add_host` lasts for the current run only, and runs once for all hosts
- `group_by` creates groups from facts: `key: "os_{{ ansible_facts['distribution'] | lower }}"`

---

# The inventory is an attack surface

These variables turn data into commands on the control node:

| Variable | Effect if an attacker controls it |
|---|---|
| `ansible_connection: local` | Tasks run on the control node |
| `ansible_python_interpreter` | Runs any program on the target |
| `ansible_ssh_common_args` | `-o ProxyCommand=...` runs on the control node |
| `ansible_host` | Sends the payload, and its secrets, elsewhere |

> **Security:** a CMDB that lets many people edit free-form fields can give them root on the fleet. Import a fixed list of fields, never a whole record.

---

# Pitfalls

- In INI, `enabled=no` inside a host line is a Python literal or a string: `"no"` is true in a condition
- In INI, `[web:vars]` values are always strings
- One host in two sibling groups with different values: the alphabetical order decides
- Production and staging in one file: one forgotten `--limit` is enough
- Group names with a dash: use underscores, a dash is not valid in a variable name

> **Lab L04.** Merge a static YAML file with a dynamic source, then derive groups with `constructed`.
