---
id: M15
title: Testing strategy
goal: Apply the right test at the right level.
duration: 85
lab: L15
core_version: "2.22"
---

# The test pyramid

<!-- talk -->

![Pyramid with syntax and lint at the base, then unit tests, Molecule, and acceptance tests on real machines at the top](../illustrations/D15.1-pyramid.svg)

*D15.1. Test pyramid. At which level is a wrong file mode the cheapest to find?*

<!-- notes: The base runs in seconds on every commit. The top runs in minutes or hours, on real hardware, before a release. A frequent mistake is to have only the top: a manual test on staging. The second mistake is to unit-test YAML, which has no logic to test. -->

---

# What each level finds

| Level | Tool | Finds | Misses |
|---|---|---|---|
| Syntax | `--syntax-check` | Broken YAML, unknown module | Everything at run time |
| Lint | `yamllint`, `ansible-lint` | Bad practices, missing modes, short names | Wrong logic |
| Unit | `pytest` | Errors in Python code | Integration with the system |
| Role | Molecule | Non-idempotent tasks, wrong result | Kernel, hardware |
| Integration | `ansible-test integration` | Module against a real service | Your playbooks |
| Acceptance | Virtual machine, real device | Boot, storage, SELinux, timing | Cost and time limits |

---

# `ansible-lint` profiles

| Profile | Adds |
|---|---|
| `min` | The files load |
| `basic` | Standard style |
| `moderate` | Names, readable tasks |
| `safety` | Risky permissions, `latest`, unpinned content |
| `shared` | Ready to publish |
| `production` | Certified content level |

```yaml file=.ansible-lint
profile: production
offline: true
exclude_paths:
```

Start an old repository at `min`, fix, and move up one profile at a time.

---

# Exceptions with a reason

```yaml
- name: Read the slot of the device
  ansible.builtin.raw: fw_printenv -n active  # noqa: command-instead-of-module
```

- One rule, on one line, with a comment that explains why
- `skip_list` in the configuration hides a rule **everywhere**: prefer `warn_list` during a migration
- Custom rules are Python classes in a directory given with `-r`

> **Security:** the scan of a repository by `ansible-lint` loads its plugins and may install its requirements. Lint untrusted code in a container without secrets.

---

# Molecule life cycle

```mermaid
stateDiagram-v2
  state "Set up" as setup {
    direction LR
    Dependency --> Create
    Create --> Prepare
  }
  state "Exercise" as exercise {
    direction LR
    Converge --> Idempotence: same playbook again
    Idempotence --> SideEffect: changed = 0
    SideEffect --> Verify
  }
  state "Tear down" as teardown {
    direction LR
    Cleanup --> Destroy
  }
  [*] --> setup
  setup --> exercise
  exercise --> teardown: verified, or any failure
  teardown --> [*]
```

*D15.2. Molecule life cycle. Which step proves idempotence?*

<!-- notes: The side effect step is optional: use it to simulate a failure, for example to stop a node, and check that verify still passes. During development, run molecule converge and molecule verify only, and keep the instances alive. -->

---

# An Ansible-native scenario

```yaml file=labs/L15-testing/solution/molecule/default/molecule.yml
ansible:
  executor:
    args:
      ansible_playbook:
        - --inventory=${MOLECULE_SCENARIO_DIRECTORY}/inventory.yml
scenario:
  test_sequence:
    - syntax
    - converge
    - idempotence
    - verify
```

- Current versions of Molecule use your inventory and your playbooks, without a driver plugin
- `create.yml` and `destroy.yml` are normal playbooks: containers, virtual machines, or cloud
- In the lab, the nodes already exist: the scenario has no `create` step

---

# Verify the behavior

```yaml file=labs/L15-testing/solution/molecule/default/verify.yml
- name: The server refuses passwords
  ansible.builtin.command:
    argv: [ssh, -o, PreferredAuthentications=password, -o, BatchMode=yes, -o, "UserKnownHostsFile=/lab/ssh/known_hosts",
           "ansible@{{ inventory_hostname }}", "true"]
  delegate_to: localhost
  become: false
  register: login
  changed_when: false
  failed_when: login.stderr is not search('Permission denied \((?!.*password).*\)')
```

Do not check that the file contains the line that you just wrote: the `template` module already guarantees it. Check what a **user of the service** sees.

---

# Containers with systemd

- Many roles need a service manager: the image must start `systemd` as PID 1
- Rootless Podman does this without extra privileges: `podman run --systemd=always`
- Docker needs a private cgroup namespace and extra capabilities: see `labs/platform/compose.yml`

| Works in a container | Needs a virtual machine |
|---|---|
| Packages, files, services, users | Kernel modules, boot loader |
| Timers, sockets, sandboxing | Partitions, LVM, LUKS |
| `nftables` in its own namespace | SELinux in enforcing mode |

---

# Choose the level

```mermaid
flowchart TD
  a[Change to test] --> b{{Python code?}}
  b -->|yes| u[Unit test]
  b -->|no| c{{Kernel, boot,<br/>disk, or SELinux?}}
  c -->|yes| v[Virtual machine]
  c -->|no| d{{Real hardware?}}
  d -->|yes| h[Test bench, labgrid]
  d -->|no| m[Molecule in a container]
  u --> e{{Talks to a service?}}
  e -->|yes| i[Integration test]
```

*D15.3. Test level selection. When is a container not enough?*

---

# `ansible-test`

```console
$ cd ansible_collections/acme/platform
$ ansible-test sanity --docker default --python 3.13
$ ansible-test units --docker default --coverage
$ ansible-test integration uboot_env --docker debian13
```

- Works only inside a directory named `ansible_collections/<namespace>/<name>`
- `sanity` compares the documentation with `argument_spec`, compiles for each Python version, and checks imports
- Ignore files, `tests/sanity/ignore-2.22.txt`, are a debt: comment each line

---

# Test the real code, not a mock of it

```python file=examples/collection/ansible_collections/acme/platform/tests/unit/test_uboot_env.py
def test_check_mode_predicts_and_writes_nothing(monkeypatch, capsys):
    arguments = {"vars": {"bootcount": 0}, "_ansible_check_mode": True}
    result, written = run(monkeypatch, capsys, arguments, "bootcount=3\n")
    assert result["changed"] is True
    assert result["diff"]["before"] == "bootcount=3\n"
    assert result["diff"]["after"] == "bootcount=0\n"
    assert written == []
```

Only the two external commands are replaced. The argument validation, the comparison, and the output are the real ones.

---

# Helpers around pytest

| Tool | Use |
|---|---|
| `pytest-ansible` | Runs unit tests of a collection, and playbooks from Python |
| `tox-ansible` | One environment for each pair of Python and ansible-core |
| `testinfra` | Tests the state of a host in Python, with no Ansible in the check |
| `molecule test --workers 4` | Runs scenarios in parallel. **Experimental** in version 26 |

`testinfra` is useful when the test must not share the code, or the assumptions, of the role. For simple checks, a `verify.yml` playbook is easier to read for the whole team.

---

# Matrix

| Axis | Values | Rule |
|---|---|---|
| `ansible-core` | Oldest supported, newest | All supported ones before a release |
| Control node Python | 3.13, 3.15 | The two ends are enough |
| Target system | Each platform in `meta/main.yml` | No claim without a test |

- `tox-ansible` generates the environments from the metadata of the collection
- Run the full matrix each night, and one combination on each merge request

---

# Limits of coverage

- 100% of the tasks executed says nothing about the **state before**: test an upgrade, not only an empty host
- Idempotence passes when a task is wrong twice in the same way
- A scenario with one host never tests `serial`, `run_once`, or `delegate_to`
- Test the failure path: a `rescue` that nobody ran is a guess

**Select by risk:** likelihood of a change × damage on failure. SSH, firewall, storage, and boot come first.

> **Lab L15.** Test the SSH role on Debian and on a RHEL-compatible system, with an idempotence check.
