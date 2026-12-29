---
id: C
title: Annotated ansible.cfg
---

# Which file is used

First match only, files are **not** merged:

1. `ANSIBLE_CONFIG`
2. `./ansible.cfg`, ignored if everyone can write to the directory
3. `~/.ansible.cfg`
4. `/etc/ansible/ansible.cfg`

An environment variable always wins against the file. Check with `ansible-config dump --only-changed`, and create a complete example with `ansible-config init --disabled`.

---

# Performance

```ini
[defaults]
; Default 5. Limit: CPU and memory of the control node, about 100 MB for each fork
forks = 50
; Default implicit. "smart" uses the cache, if it is still valid
gathering = smart
; Collect less: add only what your playbooks read
gather_subset = !all,min,network
fact_caching = ansible.builtin.jsonfile
fact_caching_connection = .cache/facts
fact_caching_timeout = 7200
```

> **Security:** the fact cache is not encrypted. Keep it out of the repository, with mode `0700`.

---

# Performance: SSH

```ini
[ssh_connection]
; Default False. Largest single gain. Incompatible with "requiretty" in sudoers
pipelining = True
ssh_args = -o ControlMaster=auto -o ControlPersist=300s
```

---

# Safety

```ini
[defaults]
; Default True. Never set it to False: use SSH certificates or a managed known_hosts
host_key_checking = True
; Prepares for ansible-core 2.24, where False becomes the default
inject_facts_as_vars = False
; Discover Python on the target, without a warning
interpreter_python = auto_silent
; Only your content, never a directory that others can write to
collections_path = ./collections:/usr/share/ansible/collections
roles_path = ./roles
; Local log: secrets are masked since 2.22, not everything else
log_path =

[inventory]
; Default False: a source that does not parse gives an empty inventory
any_unparsed_is_failed = True

[galaxy]
gpg_keyring = /etc/ansible/trusted.kbx
required_valid_signature_count = +1
```

---

# Diagnosis

| Variable or option | Effect |
|---|---|
| `ANSIBLE_DEBUG=1` | Internal messages. Very long, can contain secrets |
| `ANSIBLE_KEEP_REMOTE_FILES=1` | Keeps the payload on the target |
| `ANSIBLE_DISPLAY_TRACEBACK=error` | Python traceback for each error |
| `ANSIBLE_CALLBACK_RESULT_FORMAT=yaml` | Readable results |
| `callbacks_enabled = ansible.posix.profile_tasks` | Time of each task |
| `ANSIBLE_STDOUT_CALLBACK=ansible.posix.json` | Machine-readable output |

> **Pitfall:** an `ansible.cfg` that works on your machine and not in CI: compare the two outputs of `ansible-config dump --only-changed`, not the two files.
