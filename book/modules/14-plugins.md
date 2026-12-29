---
id: M14
title: Writing plugins
goal: Extend the control side safely.
duration: 70
lab: L14
core_version: "2.22"
---

# Choose the plugin type

| Need | Type |
|---|---|
| Transform a value in an expression | Filter |
| Answer yes or no about a value | Test |
| Get data from outside at run time | Lookup |
| Get hosts from an external source | Inventory |
| Prepare files on the control node, then call a module | Action |
| Record or forward events | Callback |
| Reach targets in a new way | Connection |

Plugins run in the control process, with its credentials. A bug or a malicious line there reaches the whole fleet.

---

# Class hierarchy

```mermaid
classDiagram
  direction TB
  class AnsiblePlugin {
    +get_option(name)
    +set_options()
  }
  class LookupBase {
    +run(terms)
  }
  class CallbackBase {
    +v2_runner_on_ok()
    +v2_playbook_on_stats()
  }
  class BaseInventoryPlugin {
    +verify_file()
    +parse()
  }
  class ConnectionBase {
    +exec_command(cmd)
  }
  class ActionBase {
    +run(tmp, task_vars)
  }
  class FilterModule {
    +filters() dict
  }
  AnsiblePlugin <|-- LookupBase
  AnsiblePlugin <|-- CallbackBase
  AnsiblePlugin <|-- BaseInventoryPlugin
  AnsiblePlugin <|-- ConnectionBase
  note for ActionBase "Separate<br/>base class"
  note for FilterModule "Plain class"
```

*D14.1. Plugin class hierarchy. Which plugins can declare configuration options?*

---

# When each plugin is called

```mermaid
sequenceDiagram
  autonumber
  participant E as Engine
  participant I as Inventory
  participant CB as Callbacks
  participant L as Filters and lookups
  participant A as Action
  participant C as Connection
  E->>I: parse the sources
  E->>CB: v2_playbook_on_start
  E->>CB: v2_playbook_on_task_start
  E->>L: evaluate when, loop, and arguments
  E->>A: run
  A->>L: evaluate options
  A->>C: exec_command
  C-->>A: result
  A-->>E: result
  E->>CB: v2_runner_on_ok(result)
  E->>CB: v2_playbook_on_stats
```

*D14.2. Plugin call points. Which plugins run in a worker, and which in the main process?*

<!-- notes: Callbacks run in the main process, one after the other: a callback that waits for a slow HTTP server slows down the whole run. Send the events to a local file or socket, and let another process forward them. -->

---

# Filters: pure functions first

```python file=examples/collection/ansible_collections/acme/platform/plugins/filter/slots.py
def other_slot(slot: str) -> str:
    """Return the inactive slot of an A/B device."""
    slots = {"a": "b", "b": "a"}
    try:
        return slots[slot]
    except (KeyError, TypeError):
        raise AnsibleFilterError(f"other_slot expects 'a' or 'b', got {slot!r}") from None


class FilterModule:
    def filters(self) -> dict:
        return {"other_slot": other_slot}
```

- No side effect, no network, no random value: a filter can run many times
- Raise `AnsibleFilterError` with the bad value in the message

---

# Where plugins are found

1. Directory next to the playbook: `filter_plugins/`, `callback_plugins/`, `library/`
2. The same directories inside a role that is in use
3. Paths of `ansible.cfg`, such as `callback_plugins`
4. Collections, by full name: `plugins/<type>/`
5. The plugins of `ansible-core`

> **Security:** the first two are searched for short names, and hold code that runs without any other declaration. In a review, treat a new file there like a change of `ansible-core` itself.

---

# Options with documentation

```python
DOCUMENTATION = """
name: siem_json
options:
  path:
    description: File that receives one JSON object for each line.
    type: path
    default: ansible-events.jsonl
    env: [{name: ACME_SIEM_PATH}]
    ini: [{section: callback_siem_json, key: path}]
"""
```

- The documentation **is** the declaration: `self.get_option('path')` reads it
- `secret: true` on an option registers its value for masking (2.22)
- Shared options go to `plugins/doc_fragments/`

---

# Lookups

```python
class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        self.set_options(var_options=variables, direct=kwargs)
        token = register_secret(self.get_option("token"))
        return [self._read(path, token) for path in terms]
```

- Always return a **list**, one element for each term
- `lookup()` joins the elements with commas; `query()` gives the list
- A lookup in a variable runs at each use: cache the result if it is expensive

> **Security:** results of a lookup are untrusted strings: Ansible does not render templates in them. Do not add the trust tag yourself to make "templates in the CMDB" work.

---

# Inventory plugins

```python
class InventoryModule(BaseInventoryPlugin, Constructable, Cacheable):
    NAME = "acme.platform.cmdb"

    def verify_file(self, path):
        return super().verify_file(path) and path.endswith(("cmdb.yml", "cmdb.yaml"))

    def parse(self, inventory, loader, path, cache=True):
        super().parse(inventory, loader, path, cache)
        self._read_config_data(path)
        for record in self._records(cache):
            self.inventory.add_host(record["name"])
            self.inventory.set_variable(record["name"], "site", record["site"])
```

- `Constructable` adds `compose`, `groups`, and `keyed_groups`. `Cacheable` adds the cache options
- `verify_file` must be fast and strict: Ansible asks each plugin for each source

---

# Callbacks: structured events

```python file=examples/collection/ansible_collections/acme/platform/plugins/callback/siem_json.py
def _emit(self, event: str, **fields: object) -> None:
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "run_id": self.run_id,
        "event": event,
        **fields,
    }
    line = mask_secrets(json.dumps(record, default=str, sort_keys=True))
    with open(self.path, "a", encoding="utf-8") as output:
        output.write(line + "\n")
```

- One JSON object on each line: any log collector reads it
- Report identifiers and states, not the whole result

---

# What masking covers in a callback

| Data | Masked before the callback gets it? |
|---|---|
| `result.result` (2.22) | Yes, at any depth |
| Task and play names | **No** |
| Warnings, deprecations, exception | **No** |
| Text that you build | **No** |
| Everything written through `Display` | Yes |

Pass the final string to `mask_secrets()` before you write it to a file, a socket, or an HTTP request.

> **Pitfall:** `name: "Set password {{ db_password }}"`. A task name is not a result, so a third-party callback can print it in clear text.

---

# Metrics and traces

- `ansible.posix.profile_tasks`: duration of each task, on the screen
- `ansible.builtin.junit`: report that every CI system can read
- `community.general.opentelemetry`: one trace for each playbook, one span for each task

```console
$ export ANSIBLE_CALLBACKS_ENABLED=community.general.opentelemetry
$ export OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4317
$ export TRACEPARENT=...     # joins the trace of the CI pipeline
```

---

# Action plugins

```python
class ActionModule(ActionBase):
    TRANSFERS_FILES = True

    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        bundle = self._find_needle("files", self._task.args["src"])
        checksum = secure_hash(bundle)                        # control node
        remote = self._connection._shell.join_path(self._make_tmp_path(), "bundle")
        self._transfer_file(bundle, remote)
        result.update(self._execute_module(                   # target
            module_name="acme.platform.install_bundle",
            module_args={"path": remote, "sha256": checksum},
            task_vars=task_vars,
        ))
        return result
```

The action plugin and the module have the same name. The user sees one task.

---

# Connection plugin: a serial console

| Method | Over a serial line |
|---|---|
| `_connect()` | Open the port, log in, detect the prompt |
| `exec_command()` | Send the command, then a marker with `$?`, and read up to the marker |
| `put_file()` | Base64 text, decoded on the target |
| `fetch_file()` | The same, in the other direction |

- Useful for the first boot of a board, before the network works
- Limit it to `raw`: at 115,200 baud, an AnsiballZ payload of 100 KB takes more than 10 seconds
- `labgrid` already solves this for test farms: see module M23

> **Lab L14.** Write a callback that emits JSON events to a SIEM without leaking secrets.
