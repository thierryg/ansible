---
id: M03
title: Installation, configuration, and toolchain
goal: Produce a reproducible control node.
duration: 60
lab: L03
core_version: "2.22"
---

# Install paths

| Method | Good for | Watch out for |
|---|---|---|
| Container, execution environment | CI, production, teams | SSH agent and volumes (M17) |
| `uv tool install ansible-core` | One workstation | Extra Python packages need `--with` |
| `pipx install ansible-core` | One workstation | `pipx inject` for extra packages |
| Virtual environment | Project isolation | Activate it in each shell |
| Distribution package | Quick test | Often old, tied to the system Python |

> **Pitfall:** a distribution package and a `pip --user` install on the same machine. `which ansible` and `ansible --version` can then disagree on the version, the Python, and the collection path.

---

# Two support ranges

| ansible-core | GA | End of life | Control node | Target | Package |
|---|---|---|---|---|---|
| **2.22** | Nov 2026 | May 2028 | 3.13 to 3.15 | 3.9 to 3.15 | 15.x |
| 2.21 | May 2026 | Nov 2027 | 3.12 to 3.14 | 3.9 to 3.14 | 14.x |
| 2.20 | Nov 2025 | May 2027 | 3.12 to 3.14 | 3.9 to 3.14 | 13.x |
| 2.16 | Nov 2023 | Ended | 3.10 to 3.12 | 2.7, 3.6 to 3.12 | 9.x |

- The Python of the control node and the Python of the target are **independent**
- Only the second one limits which machines you can manage

<!-- notes: Dates come from the official support matrix. A community package major version is only maintained until the next one ships, so ansible 14 reaches its end of life when ansible 15 is out. ansible-core versions live longer, about 18 months. -->

---

# Targets that are too old

| Option | Cost | When |
|---|---|---|
| Install a recent Python next to the system one | One `raw` task | You own the target |
| Separate execution environment with `ansible-core` 2.16 | A second image, without security fixes | RHEL 7 or 8 that you cannot change |
| `raw` and `script` only | No idempotence for free | Rescue and bootstrap |
| Replace the system | A migration project | The operating system is end of life |

```yaml
- name: Install a supported Python on RHEL 8
  ansible.builtin.raw: dnf -y install python3.12
  register: bootstrap
  changed_when: "'Installed:' in bootstrap.stdout"
```

---

# Pin two things separately

```text file=labs/platform/control/requirements.txt
ansible-core==2.22.1
ansible-builder==3.2.0
ansible-lint==26.11.1
```

```yaml file=labs/platform/control/requirements.yml
collections:
  - name: https://github.com/ansible-collections/ansible.posix.git
    type: git
    version: 2.2.2
```

- `requirements.txt` pins the engine, `requirements.yml` pins the content
- `ansible-lint` and Molecule are part of the environment: pin them too

<!-- notes: A playbook that worked yesterday and fails today without a commit almost always has an unpinned dependency. Module M20 goes one step further, with hashes and signatures. -->

---

# Which `ansible.cfg` wins?

```mermaid
flowchart TD
  start([Command starts]) --> env{{ANSIBLE_CONFIG set?}}
  env -->|yes| useenv[Use that file]
  env -->|no| cwd{{ansible.cfg in the<br/>current directory?}}
  cwd -->|yes| ww{{Directory world-writable?}}
  ww -->|yes| warn[Ignore it, with a warning]
  ww -->|no| usecwd[Use ./ansible.cfg]
  cwd -->|no| home
  warn --> home{{~/.ansible.cfg?}}
  home -->|yes| usehome[Use it]
  home -->|no| etc[Use /etc/ansible/ansible.cfg,<br/>or the defaults]
```

*D03.1. Configuration file search. Which single file does Ansible read?*

<!-- notes: Files are never merged: the first one found is the only one read. A world-writable directory is refused because an attacker could drop an ansible.cfg that points to a malicious plugin directory, which means code execution on the control node. Windows Subsystem for Linux mounts are a frequent cause of this warning. -->

---

# Precedence of one option

For each option, the highest source wins:

1. Built-in default
2. Entry in the selected `ansible.cfg`
3. Environment variable
4. Command-line option
5. Playbook keyword
6. Variable, for example `ansible_user`

> **Pitfall:** the general precedence rules are the reverse of what many people expect. `ansible-playbook -u root` loses against `ansible_user: deploy` in the inventory. To force a value, pass `-e ansible_user=root`.

---

# Read the effective configuration

```console
$ ansible-config dump --only-changed
CONFIG_FILE() = /course/labs/ansible.cfg
DEFAULT_FORKS(/course/labs/ansible.cfg) = 20
DEFAULT_HOST_LIST(/course/labs/ansible.cfg) = ['/course/labs/inventory.yml']

$ ansible-config init --disabled -t all > ansible.cfg.example
$ ansible-config list | less
$ ansible-config validate
```

The source of each value is in parentheses. This is the first command to run when a playbook behaves differently on two machines.

---

# Reference `ansible.cfg` of the course

```ini file=labs/ansible.cfg
[defaults]
inventory = /course/labs/inventory.yml
collections_path = /course/examples/collection:/usr/share/ansible/collections
remote_user = ansible
forks = 20
gathering = smart
interpreter_python = auto_silent
# Facts are read from ansible_facts only: the default becomes False in 2.24.
inject_facts_as_vars = False
callback_result_format = yaml
```

```ini file=labs/ansible.cfg
[ssh_connection]
pipelining = True
ssh_args = -o ControlMaster=auto -o ControlPersist=60s -o UserKnownHostsFile=/lab/ssh/known_hosts
```

> **Version:** `INJECT_FACTS_AS_VARS` is deprecated since 2.20 and becomes `False` in 2.24. Write `ansible_facts['distribution']`, not `ansible_distribution`.

---

# Everyday commands

| Command | Use |
|---|---|
| `ansible-doc -t module ansible.builtin.copy` | Documentation, offline, for the installed version |
| `ansible-doc -l -t lookup` | List the plugins of one type |
| `ansible-inventory --graph --vars` | What the inventory really contains |
| `ansible-console web` | Interactive shell on a group |
| `ansible-navigator run site.yml` | Run in an execution environment, with a text interface |
| `ansible-playbook --list-tasks --list-hosts` | What would run, and where |

---

# Development toolchain

```mermaid
flowchart TD
  subgraph write[Write]
    direction LR
    create[ansible-creator<br/>scaffold] --> edit[Editor<br/>language server] --> yaml[yamllint] --> lint[ansible-lint]
  end
  subgraph test[Test]
    direction LR
    unit[pytest-ansible<br/>ansible-test units] --> mol[Molecule] --> tox[tox-ansible<br/>version matrix]
  end
  subgraph ship[Release]
    direction LR
    build[ansible-galaxy build<br/>ansible-builder] --> sign[ansible-sign<br/>cosign]
  end
  write --> test --> ship
```

*D03.2. Toolchain. Which tool acts at which step between an idea and a release?*

<!-- notes: The package ansible-dev-tools installs most of these tools at once, with versions that work together. The editor extension for VS Code calls ansible-lint on save, and completes module options from the documentation of the installed collections. -->

---

# Pitfalls

- A stray `~/.ansible.cfg` changes the result on one workstation only
- `~/.ansible/collections` hides the pinned version from the project
- `ansible.cfg` in a world-writable directory is ignored: read the warning
- `pip install ansible` for one collection installs a hundred of them
- An `ansible.cfg` found through the current directory is **code**: it can load plugins

> **Lab L03.** Build a pinned environment, then find which source set each option that is not at its default value.
