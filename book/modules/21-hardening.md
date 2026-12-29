---
id: M21
title: Hardening and compliance as code
goal: Turn a security baseline into tested, auditable code.
duration: 90
lab: L21
core_version: "2.22"
---

# Baselines

| Baseline | Style | Good for |
|---|---|---|
| CIS Benchmarks | Numbered controls, two levels, by distribution | Servers, commercial audits |
| DISA STIG | Very detailed, strict | US defense |
| ANSSI-BP-028 | Four levels: minimal, intermediary, enhanced, high | European organizations, GNU/Linux in general |
| Vendor profile | Tested with the product | Appliances |

A baseline is a **starting point**. Choose a level, remove what does not apply, and write down why.

---

# Traceability

```mermaid
classDiagram
  direction LR
  class Control {
    id = LNX-SSH-01
    reference
    level
    rationale
  }
  class Variable {
    ssh_server_password_auth
  }
  class Task {
    tag = LNX-SSH-01
  }
  class Test {
    expected effective value
  }
  class Evidence {
    host, date, commit
    status
  }
  class Waiver["Exception"] {
    owner
    expiry date
    compensating measure
  }
  Control "1" --> "1..*" Task : implemented by
  Task --> Variable : reads
  Control "1" --> "1..*" Test : checked by
  Test --> Evidence : produces
  Control "1" --> "0..*" Waiver
```

*D21.1. Control traceability. Can you go from a line of the audit report to the line of code, and back?*

---

# Controls as data

```yaml file=labs/L21-hardening/solution/controls.yml
- id: LNX-SSH-01
  title: SSH refuses passwords
  command: sshd -T
  expect: "^passwordauthentication no$"
- id: LNX-SSH-02
  title: SSH refuses root
  command: sshd -T
  expect: "^permitrootlogin no$"
```

- The test reads the **effective** value, not the file that Ansible wrote
- Use your own identifiers, and map them to the numbers of the benchmark: the numbers change with each version of the benchmark
- The same list gives the audit, the report, and the documentation

---

# Audit, enforce, prove

```mermaid
sequenceDiagram
  autonumber
  participant P as Pipeline
  participant H as Host
  participant E as Evidence store
  P->>H: audit, before
  H-->>P: 9 of 14 controls pass
  P->>E: report, commit SHA, date
  P->>H: enforce (after approval)
  H-->>P: changed tasks
  P->>H: audit, after, in a new connection
  H-->>P: 14 of 14
  P->>E: report
  loop each night
    P->>H: audit only
    P->>E: report, alert on any regression
  end
```

*D21.2. Audit, enforce, and evidence loop. Why does the audit not use the result of the enforcement tasks?*

<!-- notes: A task that reports ok proves that a file has a given content. It does not prove that the service reads that file, or that a later file does not override it. The audit must use another path than the enforcement: sshd -T, sysctl, systemctl show, nft list ruleset. -->

---

# OpenSCAP

```console
$ oscap xccdf eval --profile anssi_bp28_enhanced \
    --results results.xml --report report.html \
    /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
$ oscap xccdf generate fix --fix-type ansible \
    --result-id "" results.xml > remediation.yml
```

- Good for the **audit**: independent of your code, known by auditors
- The generated playbook is a draft: hundreds of tasks, short names, no role, some risky defaults
- Copy what you need into your roles, with tests. Do not run it on production

---

# SSH

```jinja file=examples/collection/ansible_collections/acme/platform/roles/ssh_server/templates/10-hardening.conf.j2
PermitRootLogin no
PasswordAuthentication {{ ssh_server_password_auth | ternary('yes', 'no') }}
KbdInteractiveAuthentication no
MaxAuthTries {{ ssh_server_max_auth_tries }}
X11Forwarding no
AllowAgentForwarding no
```

- A drop-in in `/etc/ssh/sshd_config.d/`: the **first** value read wins, so a low number is needed
- `validate: sshd -t -f %s` before the change, new connection after it
- Post-quantum key exchange is on by default in recent OpenSSH: do not remove it with an old list of algorithms

> **Pitfall:** the most common hardening incident is `AllowGroups` without the group of the automation account.

---

# Kernel

```yaml
- name: Kernel settings
  ansible.posix.sysctl:
    name: "{{ item.key }}"
    value: "{{ item.value }}"
    sysctl_file: /etc/sysctl.d/60-hardening.conf
  loop: "{{ hardening_sysctl | dict2items }}"
```

Test each value on the target hardware first: some of them break debuggers, containers, or network drivers.

---

# Kernel: useful settings

| Setting | Effect |
|---|---|
| `kernel.kptr_restrict = 2` | Hides kernel addresses |
| `kernel.yama.ptrace_scope = 1` | A process can trace only its children |
| `kernel.unprivileged_bpf_disabled = 1` | No BPF for normal users |
| `module.sig_enforce=1`, `lockdown=integrity` | Boot parameters: signed modules only |

`install usb-storage /bin/false` in `modprobe.d` blocks a module better than `blacklist`.

---

# systemd sandboxing

```ini file=labs/L21-hardening/solution/files/hardening.conf
[Service]
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
CapabilityBoundingSet=
```

- `systemd-analyze security app.service` gives a score from 0 (safe) to 10 (exposed)
- Deploy it as a drop-in: `/etc/systemd/system/app.service.d/hardening.conf`
- Add the options one by one, and test the service after each: a crash with `SIGSYS` means that the filter is too strict

---

# SELinux

| Need | Module |
|---|---|
| Mode | `ansible.posix.selinux` |
| Boolean | `ansible.posix.seboolean` |
| File context | `community.general.sefcontext`, then `restorecon` |
| Port | `community.general.seport` |
| Custom policy | Build the `.pp` file in CI, install it with `semodule -i` |

1. Set the domain to permissive: `semanage permissive -a app_t`
2. Run the tests, and read `ausearch -m avc`
3. Fix the labels first: most denials are wrong labels, not missing rules
4. Back to enforcing

> **Pitfall:** `audit2allow` on all the denials at once also allows what an attacker tried.

---

# Files, integrity, disks

| Subject | Tool | Note |
|---|---|---|
| Firewall | `nftables` | One template, `nft -c -f`, commit-confirm (M07) |
| System calls and files | `auditd` | Rules in `/etc/audit/rules.d/`, `-e 2` at the end |
| File integrity | AIDE | Update the database **after** each approved change |
| Signed files | IMA/EVM | Appraisal needs signed packages: test for a long time |
| Encryption | LUKS2 and TPM2 | `systemd-cryptenroll --tpm2-pcrs=7`, and a recovery key |

> **Security:** an AIDE database on the host itself proves nothing against root. Store it elsewhere, or sign it.

---

# Status of a control

```mermaid
stateDiagram-v2
  [*] --> Selected
  Selected --> NotApplicable: justified
  Selected --> AuditOnly
  AuditOnly --> Enforced: tests pass, owner agrees
  AuditOnly --> Excepted: breaks a service
  Excepted --> AuditOnly: expiry date reached
  Enforced --> Regressed: drift detected
  Regressed --> Enforced: repaired
```

*D21.3. Control status. Who owns a control in the state "Excepted"?*

---

# Roll out without an outage

1. **Audit only**, on the whole fleet: know the starting point
2. Enforce on a test environment, and run the tests of the **applications**
3. Enforce on one canary of each role, and wait for a full business cycle
4. Extend with `serial`, one family of controls at a time
5. Document each exception: owner, reason, compensating measure, **expiry date**
6. Audit each night, and send the report to the evidence store

---

# Pitfalls

- SSH lock-out: keep a console access, and use commit-confirm
- `noexec` on `/tmp`: package scripts and some installers fail. Set `remote_tmp` elsewhere
- FIPS mode turned on after the installation: existing keys and databases can become unreadable
- A whole benchmark applied in one go: nobody knows which of 200 changes broke the application
- Hardening of the host, but the control node keeps a key without a passphrase

> **Lab L21.** Harden a server against a selected list of controls, and produce the reports before and after.
