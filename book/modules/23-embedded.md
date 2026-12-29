---
id: M23
title: Embedded Linux and device fleets
goal: Apply Ansible where its default assumptions do not hold.
duration: 90
lab: L23
core_version: "2.22"
---

# Broken assumptions

<!-- talk -->

| Ansible assumes | The device has |
|---|---|
| Python 3.9 or later | No Python: 30 to 50 MB of flash |
| A POSIX shell and GNU tools | BusyBox `ash`, short options |
| OpenSSH with SFTP | Dropbear, without SFTP |
| A writable root file system | squashfs, or read-only ext4 with dm-verity |
| A stable link | LTE, a few hours each day |
| A package manager | An image, updated as a whole |

---

# Which option for this device?

```mermaid
flowchart TD
  a{{Reachable from the<br/>control node?}} -->|no| pull[Update agent on the device:<br/>RAUC, SWUpdate, Mender]
  a -->|yes| b{{Must it change<br/>often in the field?}}
  b -->|no| img[Put it in the image,<br/>Ansible only triggers updates]
  b -->|yes| c{{Room for Python?}}
  c -->|yes| py[Minimal Python 3,<br/>normal modules]
  c -->|no| d{{Need idempotence<br/>and check mode?}}
  d -->|yes| bin[Static binary module,<br/>Go or Rust]
  d -->|no| raw[raw and script]
```

*D23.1. Device option decision. When is the right answer "no Ansible on the device"?*

---

# Option matrix

| Option | Flash | Idempotence | Check mode | Effort |
|---|---|---|---|---|
| `raw` | 0 | You write it | No | Low |
| `script` | 0 | You write it | No | Low |
| Static binary module | A few MB, temporary | In the module | Yes | Medium |
| Minimal Python | 10 to 50 MB | Built in | Yes | Medium |
| Update agent, image | 1 to 5 MB | By design | Not applicable | High, once |

Most products use **two**: an update agent for the system, and `raw` or a small binary for the test bench and the factory.

---

# Settings for these devices

```yaml file=labs/L23-embedded/solution/group_vars/edge.yml
ansible_user: root
ansible_ssh_transfer_method: piped
ansible_remote_tmp: /run/ansible-tmp
```

- `gather_facts: false` on the play: `setup` needs Python
- `piped` avoids two failed attempts with SFTP and SCP
- The remote temporary directory is on a tmpfs: no flash wear, and nothing left after a reboot
- `ControlPersist` is worth a lot here: a handshake takes a second on a small CPU

---

# Facts without Python

```yaml file=labs/L23-embedded/solution/tasks/facts.yml
- name: Read the state of the device
  ansible.builtin.raw: >-
    printf '{"version":"%s","active":"%s","upgrade":"%s","free_kb":%s}'
    "$(cat /run/slot/version)" "$(fw_printenv -n active)" "$(fw_printenv -n upgrade)"
    "$(df -k /slots | awk 'NR==2{print $4}')"
  register: device_raw
  changed_when: false
- name: Turn it into a variable
  ansible.builtin.set_fact:
    device: "{{ device_raw.stdout | trim | from_json }}"
```

One command for all the values: one round trip on a slow link. The shell of the device prints JSON, and the control node does the rest.

---

# Image or configuration?

| Belongs in the image (Yocto, Buildroot) | Belongs in configuration |
|---|---|
| Kernel, device tree, libraries | Server address, site name |
| Applications and their services | Certificates of the device |
| Default configuration, hardening | Calibration data |
| Public keys for update verification | Feature flags |

> **Remember:** if two devices with the same image version behave differently because of a package that someone installed, the version number means nothing any more. The image is the unit of test, and the unit of support.

---

# Slot states

```mermaid
stateDiagram-v2
  [*] --> Good
  Good --> Inactive: the other slot is confirmed
  Inactive --> Writing: update starts
  Writing --> Inactive: bad signature, or power loss
  Writing --> Trial: written, verified, activated
  Trial --> Good: health check passes, confirmed
  Trial --> Bad: boot counter reaches 0
  Bad --> Writing: next update
```

*D23.3. Slot states. What happens if the power fails in each state?*

<!-- notes: Good: nothing. Writing: the device boots the other slot, which was never touched. Trial: the counter goes down by one, and the device tries again, then falls back. No state needs a visit on site: this is the purpose of the design. -->

---

# A/B update with rollback

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant C as Control node
  participant A as Device, slot A
  participant BL as Bootloader
  participant B as Device, slot B
  C->>A: check version, battery, free space (raw)
  C->>A: stream the signed bundle
  Note over A: verify signature, write slot B
  A->>BL: set slot B active, boot count = 3
  C->>A: reboot
  BL->>B: boot slot B
  alt health check passes
    C->>B: verify version and services
    C->>BL: mark slot B good
  else boot or health check fails
    B->>BL: watchdog reset until the boot count is 0
    BL->>A: fall back to slot A
    C->>A: confirm rollback, quarantine the device
  end
```

*D23.2. A/B update with rollback. Who decides that the new version is bad?*

<!-- notes: The device decides, alone. The control node only observes. If the link is lost during the update, the watchdog and the boot counter still bring the device back to a working system. In a real product, the device should also confirm the new version by itself, after a check that it can reach its server. -->

---

# Verify on the device

```yaml file=labs/L23-embedded/solution/tasks/update.yml
- name: Verify the signature on the device
  ansible.builtin.raw: >-
    openssl pkeyutl -verify -pubin -inkey /data/update.pub -rawin
    -in /run/bundle.tar -sigfile /run/bundle.sig
  register: signature
  changed_when: false
```

- The device verifies, with a public key that is in **its** image
- A check on the control node proves nothing about what arrived
- Verify the version too: refuse an older one, or a downgrade brings back old vulnerabilities

> **Security:** use a format that is made for this: RAUC bundles and SWUpdate `.swu` files are signed, streamed, and tied to a hardware type. The lab does it by hand, to show each step.

---

# RAUC, SWUpdate, Mender

| | RAUC | SWUpdate | Mender |
|---|---|---|---|
| Bundle | Signed, verity | `.swu`, CPIO, signed | `.mender` artifact |
| Server | hawkBit, or your own | hawkBit, or built-in web server | Mender server |
| Trigger from Ansible | `rauc install URL` | `swupdate -d`, or its API | REST API of the server |
| Streaming | Yes, over HTTPS | Yes | Yes |

```yaml
- name: Start the update, the device downloads it by itself
  ansible.builtin.raw: rauc install https://updates.example.com/gw-2.4.0.raucb
  async: 0
```

The bundle goes from the server to the device, not through SSH: the control node can manage thousands of devices.

---

# U-Boot environment

```yaml file=labs/L13-modules/solution/site.yml
- name: Mark the running slot as good
  acme.platform.uboot_env:
    vars:
      upgrade_available: 0
      bootcount: 0
```

- `bootcount`, `bootlimit`, `upgrade_available`, `altbootcmd`: the standard U-Boot mechanism
- Two redundant copies of the environment: a power cut during the write leaves one valid
- With secure boot, limit the variables that Linux may write: `CONFIG_ENV_WRITEABLE_LIST`

> **Security:** a writable `bootargs` lets root on the device add `init=/bin/sh`, and defeats verified boot.

---

# Factory provisioning

1. The test station boots the board, over USB or the network
2. Ansible drives the station and the board (`raw`, serial console)
3. The board creates its private key **in** the TPM or secure element
4. The station sends the certificate request to the PKI, with the serial number
5. The station writes the certificate, the serial number, and the calibration data
6. It locks the board: fuses, JTAG, console
7. The report goes to the database: one record for each serial number

A board must pass, fail, or restart from zero. Make each step idempotent: operators **will** press the button twice.

---

# Keys that never go through a playbook

| Key | Lives in | Ansible sees |
|---|---|---|
| Secure boot signing key | HSM | A request to sign, by the CI system |
| Update signing key | HSM | The signed bundle |
| Private key of the device | TPM, secure element | The certificate request |
| Factory CA | HSM, or an online PKI | The certificate |

> **Security:** if a playbook can read the secure boot key, then the control node, its logs, its backups, and every administrator are part of your secure boot chain. Burning fuses is not reversible: never automate it without a separate approval.

---

# Hardware-in-the-loop farm

```mermaid
flowchart LR
  subgraph ci[CI]
    job[Test job]
  end
  subgraph coord[Coordination]
    lg[labgrid coordinator]
  end
  subgraph rack[Rack, managed by Ansible]
    exp[Exporter host<br/>udev rules, containers]
    exp --> ser[USB serial adapters]
    exp --> pwr[Relays, PDU]
    exp --> usb[USB hub, SD mux]
    ser & pwr & usb --> b1[Board 1]
    ser & pwr & usb --> b2[Board 2]
  end
  job -->|reserve a board| lg
  lg --> exp
  job -->|power, console, SSH| exp
```

*D23.4. Hardware-in-the-loop farm. Which parts does Ansible configure?*

---

# What Ansible does in the farm

- **Exporter hosts:** packages, `labgrid-exporter`, users, network, monitoring
- **udev rules** from the inventory: `/dev/board-<name>` for each serial adapter, matched on its serial number

```jinja
{% for board in boards %}
SUBSYSTEM=="tty", ENV{ID_SERIAL_SHORT}=="{{ board.uart_serial }}", SYMLINK+="board-{{ board.name }}"
{% endfor %}
```

- **Build hosts:** Yocto dependencies, `sstate` and download mirrors, disk space, cross toolchains
- Cheap USB adapters all have the same serial number: match on the physical port with `ID_PATH`

---

# Fleet model

```mermaid
classDiagram
  direction LR
  class Fleet
  class Site {
    timezone
    maintenance_window
  }
  class Device {
    serial
    hardware_revision
    active_slot
    version
    ring
    quarantined
  }
  class Release {
    version
    compatible_hardware
    signature
  }
  class Campaign {
    rings
    max_failures
    pause()
  }
  Fleet "1" *-- "1..*" Site
  Site "1" *-- "1..*" Device
  Campaign --> Release
  Campaign --> "1..*" Device : targets
  Device --> Release : runs
```

*D23.5. Fleet model. Which attribute stops a campaign on the wrong hardware revision?*

---

# Limits of push on a fleet

| Fleet | Method |
|---|---|
| Test bench, up to 100 devices, same network | Ansible push |
| Sites with a VPN, hundreds of devices | Push, with `serial` and long timeouts |
| Cellular links, sleeping devices | **Pull:** an agent asks for updates |
| Tens of thousands | Update server, message broker (MQTT) |

- `ansible-pull` needs Python, Git, and Ansible **on the device**: it is for gateways, not for sensors
- With an update server, Ansible manages the **server**, and publishes the campaigns through its API

> **Lab L23.** Update three devices that have no Python, then prove the rollback path with a bad release.
