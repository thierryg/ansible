---
id: M22
title: Linux system engineering
goal: Automate the risky parts of system administration.
duration: 85
lab: L22
core_version: "2.22"
---

# From bare metal to Ansible

| Distribution | Unattended installer | Handover to Ansible |
|---|---|---|
| RHEL family, Fedora | Kickstart | `%post` creates the account and its SSH CA |
| Debian | preseed | `late_command` |
| Ubuntu Server | autoinstall (cloud-init) | `user-data` |
| Any cloud image | cloud-init | `users`, `ssh_authorized_keys` |

- Keep the installer **minimal**: disks, network, one account, SSH
- Everything else belongs to Ansible: one place to read, one place to test
- Create the installer files with `template`, from the same inventory

---

# systemd units

```yaml
- name: Deploy the unit
  ansible.builtin.template:
    src: app.service.j2
    dest: /etc/systemd/system/app.service
    mode: "0644"
    validate: systemd-analyze verify %s:app.service
  notify: Restart app
- name: Unit is enabled and running
  ansible.builtin.systemd_service:
    name: app.service
    state: started
    enabled: true
    daemon_reload: true
```

---

# systemd: drop-ins, timers, and directories

- Change a packaged unit with a drop-in, never by editing the file in `/usr/lib`
- Timers replace cron: `Persistent=true` runs a job that was missed
- `tmpfiles.d` for directories in `/run`: they disappear at each boot

---

# Storage without data loss

```yaml
- name: Refuse to touch a disk that has data
  ansible.builtin.command: "blkid -p {{ data_disk }}"
  register: probe
  changed_when: false
  failed_when: probe.rc not in [0, 2]

- name: Create the volume group, on an empty disk only
  community.general.lvg:
    vg: data
    pvs: "{{ data_disk }}"
  when: probe.rc == 2
```

- `blkid -p` returns 2 when it finds nothing on the disk
- Name disks with `/dev/disk/by-id/...`: `/dev/sdb` can be another disk after a reboot
- Leave `force: true` out of every filesystem and partition task

> **Pitfall:** the inventory of the wrong host, and a playbook that creates partitions. Ask for a confirmation variable that contains the name of the host.

---

# Network configuration

| Tool | Method |
|---|---|
| NetworkManager | `community.general.nmcli`, or keyfiles in `/etc/NetworkManager/system-connections/` |
| systemd-networkd | Templates in `/etc/systemd/network/`, then `networkctl reload` |
| nmstate | Declarative state, with an automatic rollback after a timeout |
| netplan | Template, then `netplan try` for a person, `netplan apply` for a machine |

The change of the address that Ansible uses is a **commit-confirm** case (module M07). `nmstatectl apply --no-commit --timeout 60` has this built in.

---

# Kernel life cycle

- **Pin:** `ansible.builtin.dpkg_selections` with `hold`, or `versionlock` with `dnf`
- **Parameters:** `grubby` on RHEL, a file in `/etc/default/grub.d/` and `update-grub` on Debian
- **DKMS:** check `dkms status` for the **new** kernel before the reboot
- **initramfs:** `dracut` or `update-initramfs` after a change of storage or encryption
- Keep at least one kernel that is known to work

```yaml
- name: The running kernel is the expected one
  ansible.builtin.assert:
    that: ansible_facts['kernel'] is version(expected_kernel, '==')
    fail_msg: "Runs {{ ansible_facts['kernel'] }}, expected {{ expected_kernel }}"
```

---

# Rolling update of a cluster

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant C as Control node
  participant L as Load balancer
  participant N as Node (one at a time)
  C->>L: drain the node
  L-->>C: no active session
  C->>N: snapshot, then install packages
  C->>N: boot the new kernel once
  C->>N: reboot, wait for the connection
  C->>N: check kernel version, services, application
  alt healthy
    C->>N: make the new kernel the default
    C->>L: put the node back
  else unhealthy
    C->>N: reboot: the old kernel is still the default
    Note over C: stop the rollout
  end
```

*D22.1. Rolling kernel update. When does the new kernel become the default?*

<!-- notes: The new kernel becomes the default only after a successful check. If the machine does not come back at all, a hardware watchdog or a power cycle is enough to return to the old one. Tools: grub-reboot or grubby --set-default-index with a one-time entry, and bootctl set-oneshot with systemd-boot. -->

---

# Boot once, then confirm

```yaml file=labs/L22-linux-systems/solution/tasks/update-node.yml
- name: Boot the new kernel once
  ansible.builtin.copy:
    content: "{{ new_kernel }}\n"
    dest: /boot/lab/next
    mode: "0644"
- name: Reboot
  ansible.builtin.reboot:
    reboot_timeout: 60
    boot_time_command: cut -d ' ' -f 22 /proc/1/stat
    reboot_command: systemctl reboot
- name: The node runs the new kernel and is healthy
  ansible.builtin.command: /usr/local/sbin/lab-health {{ new_kernel }}
  changed_when: false
```

The lab simulates the boot loader with files, because a container has no kernel of its own. On a real machine, replace the first task with `grub-reboot` or `bootctl set-oneshot`.

---

# Decide after the reboot

```mermaid
flowchart TD
  a[Reboot on the new kernel] --> b{{Connection back<br/>before the timeout?}}
  b -->|no| p[Watchdog or power cycle:<br/>old kernel] --> f
  b -->|yes| c{{Expected version?}}
  c -->|no| f[Mark the version as bad,<br/>hold the package]
  c -->|yes| d{{Services and<br/>application healthy?}}
  d -->|no| r[Reboot on the old kernel] --> f
  d -->|yes| e[Set as default,<br/>next node]
  f --> s([Stop the rollout, alert])
```

*D22.2. Update decision and fallback. Which branch works without the control node?*

---

# Kernel regressions

- **Detect:** version, `dmesg --level=err,crit`, `systemctl --failed`, throughput and latency compared with the values from before
- **Contain:** `serial: 1` and `max_fail_percentage: 0`
- **Fall back:** the old kernel is still installed, and still the default
- **Lock:** put the bad version in the inventory, so that nobody installs it next week

```yaml
kernel_blocked_versions:
  - version: 6.12.57-1
    reason: "igc: link loss under load"
    issue: OPS-4312
    until: 2027-03-01
```

---

# The `reboot` module

- Sends the command, waits until the **boot identifier** changes, then tests the connection
- `reboot_timeout` applies to each phase, so the total can be longer
- `test_command` checks more than a login, for example `systemctl is-system-running --wait`
- `wait_for_connection` alone is not enough: it can succeed **before** the machine goes down

```yaml
- ansible.builtin.reboot:
    reboot_timeout: 900
    test_command: systemctl is-system-running --wait
  when: reboot_required | bool
```

On Debian, `/run/reboot-required` exists when a reboot is needed. On RHEL, use `dnf needs-restarting -r`.

---

# Maintenance state of a node

```mermaid
stateDiagram-v2
  [*] --> Active
  Active --> Draining: quorum is safe without this node
  Active --> Active: quorum at risk, refuse
  Draining --> Maintenance: resources moved
  Maintenance --> Updating
  Updating --> Checking
  Checking --> Active: healthy
  Checking --> Quarantine: unhealthy
  Quarantine --> Maintenance: repaired by a person
```

*D22.3. Node maintenance. Which check must come before "Draining"?*

---

# Cluster-aware maintenance

- Check **quorum** first: with 3 nodes, only one may be away
- Put the cluster in maintenance mode before you stop a resource: `pcs node maintenance`, `kubectl drain`, `ceph osd set noout`
- **Fencing** can restart your node during the update: know how your cluster detects a failure
- Wait until the replication has caught up before the next node: with PostgreSQL, compare the `lsn` values

```yaml
- hosts: cluster
  serial: 1
  max_fail_percentage: 0
```

---

# Base services

| Service | Points to check |
|---|---|
| Time | `chrony`, at least 4 sources, monitored offset: certificates and logs depend on it |
| PKI | Automatic renewal on the host, and an alert at one third of the remaining life |
| Logs | Sent to another machine, with a limit on the local journal |
| Backup | A **restore** test by a scheduled playbook |
| Monitoring | A silence during maintenance, created and removed by the playbook |

> **Lab L22.** Patch a three-node cluster. One node fails its health check on purpose, and must come back on the old version.
