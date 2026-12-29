---
id: M11
title: Connections and privilege escalation
goal: Control the transport and the privilege path.
duration: 60
lab: L11
core_version: "2.22"
---

# Connection plugins

| Plugin | Collection | Target |
|---|---|---|
| `ssh` | `ansible.builtin` | Unix, through the OpenSSH client |
| `local` | `ansible.builtin` | The control node |
| `psrp`, `winrm` | `ansible.builtin` | Windows |
| `podman`, `docker` | `containers.podman`, `community.docker` | Containers |
| `network_cli`, `httpapi`, `netconf` | `ansible.netcommon` | Network equipment |

The `ssh` plugin starts the real `ssh` program: `~/.ssh/config`, agents, certificates, and hardware keys all work.

---

# Connection classes

```mermaid
classDiagram
  direction TB
  class ConnectionBase {
    <<abstract>>
    +has_pipelining
    +become
    +exec_command(cmd, in_data)
    +put_file(src, dest)
    +fetch_file(src, dest)
    +reset()
    +close()
  }
  class SshConnection["ssh.Connection"] {
    #_build_command()
    #_file_transport_command()
  }
  class LocalConnection["local.Connection"]
  class PsrpConnection["psrp.Connection"]
  class NetworkConnectionBase {
    +queue_message()
  }
  class NetworkCli["network_cli.Connection"]
  class BecomeBase {
    +prompt
    +build_become_command(cmd, shell)
  }
  ConnectionBase <|-- SshConnection
  ConnectionBase <|-- LocalConnection
  ConnectionBase <|-- PsrpConnection
  ConnectionBase <|-- NetworkConnectionBase
  NetworkConnectionBase <|-- NetworkCli
  ConnectionBase o-- BecomeBase
```

*D11.3. ConnectionBase hierarchy. Which three methods must a new transport implement?*

---

# SSH multiplexing

- The first task opens a **master** connection and a control socket
- The next tasks open a **channel** in it: no key exchange, no authentication
- `ControlPersist=60s` keeps the master alive between tasks

```ini
[ssh_connection]
ssh_args = -o ControlMaster=auto -o ControlPersist=60s
control_path_dir = ~/.ansible/cp
```

> **Pitfall:** the socket survives a change of groups, `sshd_config`, or firewall. A test through an old master proves nothing. Use `meta: reset_connection`.

---

# Through a bastion

```mermaid
sequenceDiagram
  autonumber
  participant C as Control node
  participant B as Bastion
  participant T as Isolated host
  C->>B: SSH, user certificate
  B-->>C: host certificate, checked with the CA
  C->>B: direct-tcpip channel to T, port 22
  B->>T: TCP connection
  C->>T: second SSH session, end to end encrypted
  Note over C,T: master socket created on the control node
  loop next tasks
    C->>T: new channel in the same master
  end
```

*D11.1. Bastion and SSH multiplexing. What can the bastion read?*

<!-- notes: With ProxyJump, the bastion only forwards bytes: it sees neither the commands nor the payload. The private key stays on the control node. With agent forwarding, on the contrary, root on the bastion can use your key while you are connected. -->

---

# Bastion configuration

```yaml file=labs/L11-connections/solution/inventory.yml
isolated:
  hosts:
    iso1:
  vars:
    ansible_ssh_common_args: >-
      -o ProxyJump=ansible@bastion
```

- `ProxyJump` opens a second SSH client: it reads `~/.ssh/config`, not `ssh_args`
- Put the identity and the known hosts of the bastion in an SSH configuration file

> **Security:** never use `ForwardAgent yes` on a shared bastion. Anyone with root there can use the forwarded agent.

---

# SSH certificates

<!-- talk -->

| | `authorized_keys` | Certificates |
|---|---|---|
| On each host | One line for each person | One CA public key |
| Expiry | None | Minutes or hours |
| Revocation | Edit every host | Wait for the expiry, or publish a KRL |
| Who logged in | A key fingerprint | A name in the log |

```console
$ ssh-keygen -s user_ca -I "ci-job-4711" -n ansible -V +15m id_ed25519.pub
```

The CA key stays in a secrets manager that signs on request. Module M19 shows the same idea for database accounts.

---

# Keys in hardware

| Key | For | Limit |
|---|---|---|
| FIDO2: `ssh-keygen -t ed25519-sk` | A person at a workstation | Asks for a touch: not for a pipeline |
| TPM: `ssh-tpm-agent`, PKCS#11 | A fixed control node | Tied to one machine |
| HSM or KMS, signs certificates | The SSH CA | Must be available for each run |

- A person authenticates with FIDO2, receives a certificate for 15 minutes, and starts the playbook: one touch, not one for each host
- `ControlPersist` avoids a second touch for the next tasks

---

# Host key verification stays on

| Way to distribute host keys | Scale |
|---|---|
| Host CA: `@cert-authority *.example.com ssh-ed25519 ...` | Any |
| `known_hosts` built from the provisioning tool | Hundreds |
| Cloud console output, read once at creation | Tens |
| `ssh-keyscan` on a network that you trust | Labs only |

> **Security:** `host_key_checking = False` accepts any machine that answers at that address. With `become`, you then send it your sudo password, and every secret in the payload. Tutorials use this option: do not copy it.

---

# File transfer

- `ansible_ssh_transfer_method`: `smart` tries `sftp`, then `scp`, then `piped`
- `piped` uses `dd` through the shell: it works without an SFTP server
- Dropbear has no SFTP server of its own: set `piped` and save the failed attempts

```yaml file=labs/inventory.yml
ansible_user: root
# Dropbear has no SFTP server.
ansible_ssh_transfer_method: piped
```

---

# `become`

```yaml
become: true
become_method: ansible.builtin.sudo      # su, runas; doas, machinectl in community.general
become_user: postgres                    # root by default
become_flags: "-H -S"
```

- SSH user and become user are two decisions: connect as `ansible`, act as `root` or `postgres`
- Set `become` on the tasks that need it, not on the whole play by reflex
- `become_user` alone does nothing: `become: true` is also necessary

---

# From one unprivileged user to another

```mermaid
flowchart TD
  a[Login user: ansible] --> b{{become_user is root?}}
  b -->|yes| ok[root can read the temporary files]
  b -->|no| p{{Pipelining, and the<br/>task sends no file?}}
  p -->|yes| ok2[Nothing is written to disk]
  p -->|no| acl{{setfacl works?}}
  acl -->|yes| ok3[ACL for the become user only]
  acl -->|no| chown{{chown works?}}
  chown -->|no| grp{{Common group set?}}
  grp -->|no| fail[Error: refuse to use<br/>a world-readable file]
  classDef bad fill:#fbeeed,stroke:#a3261f
  class fail bad
```

*D11.2. Privilege transition and temporary files. Why does `become_user: postgres` need the `acl` package?*

<!-- notes: The login user writes the payload, and the become user must read it. ACLs solve this without opening the file to everyone. The option world_readable_temp exists, but it exposes module arguments to every local user. Install the acl package, or turn on pipelining. -->

---

# Pipelining and `requiretty`

- Pipelining sends the payload through standard input: no temporary file, two or three round trips less
- It does not work if sudo has `requiretty`: `Defaults requiretty` was common on RHEL 6, and is no longer the default
- It is off by default for compatibility: turn it on, and remove `requiretty` for the automation account

```text
Defaults:ansible !requiretty
```

---

# Least privilege with sudo

A sudo allowlist fits poorly with Ansible, because the command is always the same:

```text
/bin/sh -c 'echo BECOME-SUCCESS-xyz ; /usr/bin/python3'
```

- Allowing it means allowing everything
- The arguments that matter are inside the payload, which sudo does not see

**What works better:**

- A dedicated account, with short-lived certificates, from the control node only (`from=`)
- `log_input`, or `auditd`, on that account
- `ansible-pull` on hosts where nobody may have remote root
- For one operation only: a script on the host, allowed by its exact path, called with `command`

> **Lab L11.** Reach an isolated host through a bastion with short-lived SSH certificates.
