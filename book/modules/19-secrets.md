---
id: M19
title: Secrets management
goal: Keep secrets out of Git, logs, process lists, and temporary files.
duration: 80
lab: L19
core_version: "2.22"
---

# Life cycle of a secret

```mermaid
stateDiagram-v2
  [*] --> Created: generated, never typed
  Created --> Distributed: to one consumer
  Distributed --> InUse
  InUse --> Rotated: schedule, or departure
  Rotated --> InUse: new version
  InUse --> Leaked: found in a log or in Git
  Leaked --> Revoked: at once
  Rotated --> Revoked: old version
  Revoked --> [*]
```

*D19.4. Secret life cycle. How many minutes do you need between "leaked" and "revoked"?*

<!-- notes: This question is the best measure of maturity. If the answer is "we do not know who uses this password", an encrypted file does not solve the problem. Short-lived credentials make the question less important, because they expire before you can answer. -->

---

# Ansible Vault: what it does

![Vault file with its header, then hexadecimal text that holds the salt, the HMAC, and the ciphertext, and the derivation of three keys from the password](../illustrations/D19.1-vault.svg)

*D19.1. Vault envelope. What does an attacker need to test one password?*

<!-- notes: One password goes through PBKDF2-HMAC-SHA256 with 10,000 iterations and a random 32-byte salt. The result gives the AES key, the HMAC key, and the initial counter. The HMAC check comes first, so an attacker with the file can test passwords offline, at the speed of the hardware. 10,000 iterations is low by current standards: the password must carry the strength. Use at least 20 random characters. -->

---

# Use Vault well

```console
$ ansible-vault encrypt --vault-id prod@prompt group_vars/prod/vault.yml
$ ansible-vault encrypt_string --vault-id prod@~/.vault/prod.sh --stdin-name db_password
$ ansible-vault rekey --vault-id prod@old --new-vault-id prod@new group_vars/prod/vault.yml
$ git config diff.ansible-vault.textconv "ansible-vault view"
```

- Two files: `vars.yml` in clear text refers to `vault_*` variables in `vault.yml`
- One vault ID for each environment: a developer has `dev`, only the CI has `prod`
- `--vault-id prod@script-client.sh`: an executable whose name ends in `-client` receives `--vault-id`

---

# A password that no file contains

```bash
#!/bin/sh
# vault-client.sh: unseal the vault password with the TPM of this machine
exec clevis decrypt < "$HOME/.config/ansible/vault-prod.jwe"
```

| Source | Protects against |
|---|---|
| Password manager CLI (`pass`, `op`, `bw`) | A copy of the disk |
| TPM 2.0, through `clevis` or `systemd-creds` | Use on another machine |
| Hardware token, through `age-plugin-yubikey` or GPG | Use without a touch |
| Secrets manager | Loss of control: access is logged and can be revoked |

---

# Limits of Vault

| Limit | Consequence |
|---|---|
| Symmetric password | Everyone who can read can also write |
| No access log | You never know who decrypted |
| No revocation | A person who left keeps old copies |
| Git keeps history | `rekey` does not protect previous commits |
| Offline attack | A weak password falls |

> **Remember:** `rekey` changes the password of the **file**. After a leak, you must change the **secrets** inside it.

---

# SOPS with age

```yaml
db_user: app
db_password: ENC[AES256_GCM,data:p673w==,iv:...,tag:...,type:str]
sops:
  age:
    - recipient: age1ql3z7hjy54pw3hyww5ayyfg7zqgvc7w3j2elw8zmrj2kg5sfn9aqmcac8p
```

- Keys stay readable, only values are encrypted: useful diffs
- Asymmetric: add a recipient without sharing a password
- The same file works with Flux, Argo CD, OpenTofu, and Ansible (`community.sops`)

It still has no access log and no revocation. For that, you need a service.

---

# External secrets managers

| | Files (Vault, SOPS) | Service (HashiCorp Vault, OpenBao, cloud) |
|---|---|---|
| Works offline | Yes | No |
| Access log | No | Yes |
| Revocation | No | Yes |
| Dynamic credentials | No | Yes |
| To operate | Nothing | Backup, unseal, upgrades, availability |

```yaml
db_password: "{{ lookup('community.hashi_vault.vault_kv2_get', 'app/db', engine_mount_point='kv').secret.password }}"
```

Read at run time, on the control node. The secret never enters Git.

<!-- notes: OpenBao is the open source fork of HashiCorp Vault, managed under the Linux Foundation. The two products have the same API for everything that this module uses. -->

---

# Dynamic credentials

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant A as ansible-playbook
  participant V as OpenBao
  participant D as PostgreSQL
  participant S as Application server
  A->>V: login (OIDC, AppRole, or certificate)
  V-->>A: token, short life
  A->>V: read database/creds/app
  V->>D: CREATE ROLE v-app-x7 VALID UNTIL +1h
  V-->>A: user, password, lease identifier
  A->>S: deploy the configuration
  S->>D: connect as v-app-x7
  Note over V,D: at the end of the lease
  V->>D: DROP ROLE v-app-x7
```

*D19.2. Dynamic database credential. What is still valid if the backup of the server leaks next week?*

<!-- notes: Nothing. Each deployment has its own account, so the database log also shows which deployment did what. For a long-running application, let an agent on the server renew the lease: Ansible should not be the renewal mechanism. -->

---

# In a playbook

```yaml file=labs/L19-secrets/solution/site.yml
- name: Request a database account for this deployment
  ansible.builtin.uri:
    url: "{{ bao_addr }}/v1/database/creds/app"
    headers:
      X-Vault-Token: "{{ bao_token }}"
    return_content: true
  register: lease
  delegate_to: localhost
  become: false
  no_log: true
- name: Keep the account, and mask its password everywhere
  ansible.builtin.set_fact:
    db_user: "{{ lease.json.data.username }}"
    db_password: "{{ lease.json.data.password | ansible.builtin.register_secret }}"
    db_lease: "{{ lease.json.lease_id }}"
  no_log: true
```

Until `register_secret` runs, nothing masks the password: only `no_log` hides the response of the first task.

---

# Where secrets leak

<!-- talk -->

```mermaid
flowchart LR
  s((Secret)) --> a[Task output, -v]
  s --> b[--diff of a template]
  s --> c[Command line,<br/>visible in ps]
  s --> d[Fact cache on disk]
  s --> e[Kept temporary files]
  s --> f[CI artifacts, cache]
  s --> g[Third-party callback]
  s --> h[Journal of the target]
  a & b & h -->|masked if registered| m[(2.22 masking)]
  c & d & e & f -->|not masked| x[(Your job)]
  g -->|results only| m
  classDef bad fill:#fbeeed,stroke:#a3261f
  class c,d,e,f,x bad
```

*D19.3. Leak channels. Which ones does `no_log` close?*

---

# Secret masking in 2.22

**Registered automatically**, then replaced by `$REDACTED$` in all output:

- Decrypted Vault values
- Module options with `no_log: true`
- Passwords typed at a prompt, and `vars_prompt` with `private: true`
- Plugin options with `secret: true`

**Registered by you:**

```yaml
api_token: "{{ lookup('ansible.builtin.env', 'API_TOKEN') | ansible.builtin.register_secret }}"
report: "{{ raw_text | ansible.builtin.mask_secrets }}"
```

> **Version:** results now keep the real value of `no_log` options, and only the output is masked. Before 2.22, they contained `VALUE_SPECIFIED_IN_NO_LOG_PARAMETER`.

---

# Limits of masking

| Case | Masked? |
|---|---|
| Exact value, anywhere in a line | Yes |
| Value inside JSON, with escaped characters | Yes |
| Base64, URL-encoded, or hashed copy | **No** |
| File written by `copy` or `template` | **No**, this is the purpose of the file |
| Python `logging` of a library, in `log_path` | **No** |
| `persistent_log_messages` of network connections | **No** |

- A one-character secret is masked **in every word**: the output becomes unreadable, and shows the secret by its gaps
- Masking is a safety net. It does not replace `no_log` on a task whose whole result is sensitive

---

# Command lines and environment

```yaml
# Wrong: visible in ps, in the journal, and in the audit log
- ansible.builtin.command: mysql -u app -p{{ db_password }} -e 'select 1'

# Better: standard input
- ansible.builtin.command:
    argv: [psql, -h, db1, -U, "{{ db_user }}", -c, "select 1"]
  environment:
    PGPASSFILE: /run/app/pgpass
```

- `/proc/<pid>/cmdline` is readable by every local user by default
- `/proc/<pid>/environ` is readable by the same user and root
- Best: `LoadCredential=` or `LoadCredentialEncrypted=` in the systemd unit

---

# Find secrets before they leave

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.0
    hooks:
      - id: gitleaks
```

If a secret is already in Git:

1. **Revoke** it: assume that it is known
2. Create a new one, in the secrets manager
3. Search the logs for its use
4. Clean the history only if needed (`git filter-repo`): clones and forks keep it anyway

> **Lab L19.** Move a deployment from a static password to dynamic credentials, then try to make each secret leak.
