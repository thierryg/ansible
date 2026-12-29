---
id: M24
title: Provisioning, cloud, and containers
goal: Define clear boundaries between IaC tools.
duration: 50
lab: L24
core_version: "2.22"
---

# Who does what

```mermaid
flowchart TD
  subgraph before[Before the machine runs]
    direction LR
    packer[Packer and Ansible<br/>golden image] -->|image ID| tofu[OpenTofu, Terraform<br/>network, machines, DNS]
    tofu -->|creates the machine| ci[cloud-init<br/>account, SSH CA]
  end
  subgraph after[After the first boot]
    direction LR
    ans[Ansible<br/>services, updates] -->|cluster nodes| k8s[GitOps controller<br/>applications]
  end
  before -->|reachable over SSH| after
```

*D24.1. Tool responsibilities. What is passed from one tool to the next?*

---

# Choose the boundary

- **OpenTofu** owns what an API creates and destroys
- **Ansible** owns what is **inside** the machine, and the order of operations between machines
- One object, one owner: if both manage a security group, they undo each other's changes
- Do not call Ansible from a `local-exec` provisioner: a failure leaves the resource "tainted", and the output is lost

> **Remember:** the test is simple: "if I delete this line, should the object disappear?" If yes, it belongs to the tool that has a state file.

---

# From resource to configuration

```mermaid
sequenceDiagram
  autonumber
  participant P as Pipeline
  participant T as OpenTofu
  participant C as Cloud or libvirt
  participant V as New machine
  participant A as Ansible
  P->>T: apply
  T->>C: create the machines, with user-data
  C->>V: boot, cloud-init
  T-->>P: outputs: names, addresses, groups
  P->>A: run, inventory built from the outputs
  A->>V: wait_for_connection
  A->>V: cloud-init status --wait
  A->>V: configure
```

*D24.2. From provisioning to configuration. Why wait for cloud-init, when SSH already answers?*

<!-- notes: cloud-init often holds the lock of the package manager for a few minutes after SSH is up. Without the wait, the first package task fails with a lock error, once in three runs. Note that cloud-init status returns 2 when it is done with recoverable errors: accept it on purpose, or treat it as a failure. -->

---

# Pass data between the tools

| Method | Principle | Limit |
|---|---|---|
| Outputs to inventory | `tofu output -json`, read by a script | Needs access to the state |
| Cloud inventory plugin | Tags on the machines | One plugin for each cloud |
| `cloud.terraform` collection | Resources of type `ansible_host` | Couples the two projects |
| cloud-init and `ansible-pull` | The machine configures itself | No central result |

```python file=labs/L24-provisioning/solution/inventory/tofu.py
def read_outputs() -> dict:
    command = ["tofu", f"-chdir={PROJECT}", "output", "-json", "machines"]
    return json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)
```

---

# Golden images

```hcl
source "qemu" "debian" { iso_url = "..." }

build {
  sources = ["source.qemu.debian"]
  provisioner "ansible" {
    playbook_file   = "image.yml"
    extra_arguments = ["--tags", "image"]
  }
}
```

- The **same roles** build the image and configure the running machine
- Image: slow and common tasks. First boot: what differs between machines
- Remove the machine identity at the end: SSH host keys, `/etc/machine-id`, logs, `cloud-init clean`

---

# Podman and Quadlet

```ini
# /etc/containers/systemd/app.container
[Container]
Image=registry.example.com/app@sha256:41ab...
PublishPort=8080:8080
ReadOnly=true
Secret=app_db,type=env,target=DB_PASSWORD

[Service]
Restart=always

[Install]
WantedBy=multi-user.target
```

- A Quadlet file is a normal systemd unit: `template`, `daemon_reload`, `systemd_service`
- `containers.podman.podman_container` can also create the unit file: `state: quadlet`
- Good for one to a few machines, and for embedded gateways, without an orchestrator

---

# Kubernetes

| Task | Tool |
|---|---|
| Install and update the nodes | **Ansible** |
| Bootstrap the GitOps controller | Ansible, `kubernetes.core.helm`, once |
| Deploy the applications | Argo CD or Flux |
| One-time migration with several steps | Ansible, `kubernetes.core.k8s` |

`kubernetes.core.k8s` applies a manifest when you run it. A controller compares all the time, and repairs. For applications, the second model is better.

---

# Network and Windows

| | Network device | Windows |
|---|---|---|
| Connection | `network_cli`, `netconf`, `httpapi` | `psrp`, `winrm`, or `ssh` |
| Modules run on | The control node | The target, in PowerShell |
| Typical content | `cisco.ios.ios_vlans`, `arista.eos.eos_bgp_global` | `ansible.windows.win_package` |
| Escalation | `become_method: enable` | `become_method: runas` |

- **Resource modules** have a `state`: `merged`, `replaced`, `overridden`, `deleted`, `gathered`

> **Pitfall:** `state: overridden` also removes what is not in your list. On interfaces, that can include the one you are connected through.

> **Lab L24.** Describe machines with OpenTofu, then configure them through a dynamic inventory.
