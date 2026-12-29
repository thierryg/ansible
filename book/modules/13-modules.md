---
id: M13
title: Writing modules
goal: Deliver a production-grade module.
duration: 100
lab: L13
core_version: "2.22"
---

# When to write a module

| Situation | Best choice |
|---|---|
| Several existing modules in sequence | Role |
| One command, simple idempotence | `command` with `creates` or `changed_when` |
| Parse, compare, and change structured state | **Module** |
| Logic that needs data of the control node | Action plugin |
| Transform data, no side effect | Filter plugin |
| Target without Python | Static binary module, or `raw` |

A good sign: your playbook has three tasks, `command`, `set_fact`, and `command` with a `when`, only to imitate a comparison.

---

# Structure

```mermaid
classDiagram
  direction LR
  class AnsibleModule {
    +params
    +check_mode
    +run_command(argv)
    +atomic_move(src, dest)
    +exit_json(**result)
    +fail_json(msg)
    +warn(msg)
  }
  class uboot_env {
    DOCUMENTATION
    EXAMPLES
    RETURN
    +main()
  }
  class Environment["UbootEnv"] {
    +read() dict
    +plan(wanted, state) dict
    +write(changes)
  }
  class argument_spec {
    vars : dict
    state : present or absent
    config : path
  }
  uboot_env ..> AnsibleModule : creates
  uboot_env ..> Environment : delegates to
  AnsibleModule ..> argument_spec : validates
```

*D13.1. Module structure. Which part can you test without a target?*

<!-- notes: Keep the logic in a class or in functions that do not know AnsibleModule. The method plan takes two dictionaries and returns one: it needs no mock and no container. Only main() deals with Ansible. -->

---

# Declare the interface

```python file=examples/collection/ansible_collections/acme/platform/plugins/modules/uboot_env.py
module = AnsibleModule(
    argument_spec={
        "vars": {"type": "dict", "required": True},
        "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
        "config": {"type": "path"},
    },
    supports_check_mode=True,
)
```

- Types: `str`, `int`, `bool`, `list`, `dict`, `path`, `raw`, `jsonarg`, `bits`
- Relations: `mutually_exclusive`, `required_together`, `required_one_of`, `required_if`, `required_by`
- Validation runs before your code: do not repeat it

---

# Algorithm of an idempotent module

<!-- talk -->

```mermaid
flowchart TD
  a([Start]) --> b[Validate the arguments]
  b --> c[Read the current state]
  c --> d[Compute the difference]
  d --> e{{Empty?}}
  e -->|yes| ok[exit: changed = false]
  e -->|no| f{{check mode?}}
  f -->|yes| pred[exit: changed = true,<br/>nothing written]
  f -->|no| g[Apply]
  g --> h{{Success?}}
  h -->|no| err[fail_json with stderr]
  h -->|yes| done[exit: changed = true]
```

*D13.2. Idempotent module algorithm. Where does check mode leave the normal path?*

<!-- notes: Check mode goes through the same code as a real run until the write. If you handle check mode at the beginning of the function, the prediction and the real behavior will differ sooner or later. -->

---

# Compare, then act

```python file=examples/collection/ansible_collections/acme/platform/plugins/modules/uboot_env.py
def plan(current: dict[str, str], wanted: dict[str, str], state: str) -> dict[str, str | None]:
    """Return the variables to write. None means: delete the variable."""
    if state == "absent":
        return {name: None for name in wanted if name in current}
    return {name: value for name, value in wanted.items() if current.get(name) != value}
```

```python file=examples/collection/ansible_collections/acme/platform/plugins/modules/uboot_env.py
    if changes and not module.check_mode:
        environment.write(changes)
    module.exit_json(changed=bool(changes), diff=diff, names=sorted(changes))
```

`changed` comes from the comparison, never from "the command succeeded".

---

# Check mode and diff

```mermaid
sequenceDiagram
  autonumber
  participant P as Playbook, --check --diff
  participant M as Module
  participant S as System
  P->>M: _ansible_check_mode = true, _ansible_diff = true
  M->>S: read the current state
  S-->>M: bootcount = 3
  Note over M: plan: bootcount 3 to 0
  M-->>P: changed = true, diff = before and after
  Note over S: nothing was written
  Note over P: the callback prints the diff
```

*D13.3. Check mode and diff exchange. Who formats the difference for the user?*

---

# The diff structure

```python
diff = {
    "before_header": "U-Boot environment",
    "after_header": "U-Boot environment",
    "before": "bootcount=3\nupgrade_available=1\n",
    "after": "bootcount=0\nupgrade_available=1\n",
}
module.exit_json(changed=True, diff=diff)
```

- End each text with a newline, and sort the lines
- Show only what the module manages, not the whole file
- Remove secret values from the diff

---

# Report errors

```python
module.warn("fw_env.config has one copy only: a power cut can destroy the environment")
module.deprecate("The option 'file' is replaced by 'config'", version="3.0.0", collection_name="acme.platform")
module.fail_json(msg="fw_setenv failed: read-only file system", rc=1, stderr=err)
```

- `msg` says what failed, on what, and what to do. Add `rc`, `stdout`, and `stderr` of the command
- Catch the exceptions that you can explain. Leave the others: since 2.19, the engine reports them with a traceback
- Never report a failure as `ok` with a warning: the pipeline reads the exit code, not the text

---

# Run commands safely

```python file=examples/collection/ansible_collections/acme/platform/plugins/modules/uboot_env.py
def run(self, name: str, *arguments: str, data: str | None = None) -> str:
    argv = [self.module.get_bin_path(name, required=True)]
    if self.config:
        argv += ["-c", self.config]
    rc, out, err = self.module.run_command([*argv, *arguments], data=data)
    if rc != 0:
        self.module.fail_json(msg=f"{name} failed: {err.strip()}", rc=rc, stdout=out, stderr=err)
    return out
```

- Pass a **list**: no shell, no quoting, no injection
- `get_bin_path` looks in `/sbin` too, and fails with a clear message
- `run_command` sets `LANGUAGE`, `LC_ALL`, and others when you use `run_command_environ_update`

---

# Write files safely

- Write to a temporary file in the **same file system**, then `module.atomic_move()`
- `atomic_move` keeps the owner, the mode, and the SELinux context
- `add_file_common_args=True` gives you `owner`, `group`, `mode`, and `selevel`

```python
handle, path = tempfile.mkstemp(dir=module.tmpdir)
with os.fdopen(handle, "w") as output:
    output.write(content)
module.atomic_move(path, module.params["dest"])
```

> **Security:** "check that the file exists, then open it" is a race. An attacker with access to the directory can replace the file by a link between the two steps. Open it once, and work on the descriptor.

---

# Secrets in a module

```python
argument_spec = {"token": {"type": "str", "no_log": True}}
```

```python
from ansible.module_utils.secrets import register_secret   # 2.22

session = register_secret(response["session_token"])       # discovered at run time
```

- `no_log: True` keeps the value out of the logs and masks it in the output
- Register each secret that the module discovers: a new token, a generated password

> **Version:** since 2.22, the result keeps the **real** value, and masking happens when Ansible writes its output. Code that compares with `VALUE_SPECIFIED_IN_NO_LOG_PARAMETER` no longer works.

---

# Documentation is part of the code

```yaml file=examples/collection/ansible_collections/acme/platform/plugins/modules/uboot_env.py
module: uboot_env
short_description: Manage U-Boot environment variables from Linux
version_added: "1.0.0"
description:
  - Reads and writes the U-Boot environment with C(fw_printenv) and C(fw_setenv).
  - All the changes of one task are written in one operation.
```

- `DOCUMENTATION`, `EXAMPLES`, and `RETURN` are YAML strings at the top of the module
- `ansible-test sanity --test validate-modules` compares them with `argument_spec`
- `C(...)` is code, `O(...)` an option, `V(...)` a value, `M(...)` a module

---

# Shared code and dependencies

```python
import traceback
from ansible.module_utils.basic import AnsibleModule, missing_required_lib

try:
    import gpiod
except ImportError:
    HAS_GPIOD, GPIOD_ERROR = False, traceback.format_exc()
else:
    HAS_GPIOD, GPIOD_ERROR = True, None

# in main()
if not HAS_GPIOD:
    module.fail_json(msg=missing_required_lib("gpiod"), exception=GPIOD_ERROR)
```

- Shared code goes to `plugins/module_utils/`: AnsiballZ packs what you import
- Only `module_utils` is packed: any other library must exist on the target

---

# `_info` and `_facts`

| | `x_info` | `x_facts` |
|---|---|---|
| Returns | A normal result, for `register` | `ansible_facts`, set on the host |
| `changed` | Always `false` | Always `false` |
| Use | The state of something you ask for | The state of the host itself |

A module that both changes and reports everything becomes hard to use. Split it: `uboot_env` and `uboot_env_info`.

---

# Modules without Python

A module can be any executable: Ansible detects a binary, transfers it, and passes a file with the JSON arguments.

```go
func main() {
    data, _ := os.ReadFile(os.Args[1])          // JSON arguments
    var args struct{ Name, Value string }
    if err := json.Unmarshal(data, &args); err != nil {
        fail("invalid arguments: " + err.Error())
    }
    changed := apply(args.Name, args.Value)
    json.NewEncoder(os.Stdout).Encode(map[string]any{"changed": changed})
}
```

- Build a static binary for each architecture: `CGO_ENABLED=0 GOARCH=arm64`
- The size matters: a few megabytes on each call, over a slow link
- Install it once on the device and call it with `raw` if the link is slow

---

# Security review of a module

- [x] No `shell=True`, no `use_unsafe_shell`, arguments as a list
- [x] `no_log` on each secret option, `register_secret` on each discovered secret
- [x] Temporary files in `module.tmpdir`, created with `mkstemp`
- [x] Paths checked if they come from outside: `..`, symbolic links
- [x] TLS verification on by default (`validate_certs: true`)
- [x] Errors that explain the cause and leak nothing

> **Lab L13.** Write `uboot_env`, which manages U-Boot environment variables, with check mode, diff mode, and unit tests.
