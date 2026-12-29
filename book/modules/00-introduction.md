---
id: M00
title: Course introduction and lab bootstrap
goal: Every participant has a working lab before the theory starts.
duration: 30
lab: L00
core_version: "2.22"
---

# What you will be able to do

- Explain what happens between `ansible-playbook site.yml` and a changed file on a target
- Predict variable resolution, templating, and handler behavior
- Build tested roles, collections, modules, and plugins
- Profile a slow run and choose the right fix
- Threat-model an automation platform and protect its secrets and supply chain
- Automate targets that have no Python, a read-only root, and A/B updates

<!-- notes: This course is for engineers who already know Linux, SSH, Git, YAML, and basic Python. It spends little time on "what is a server" and a lot of time on what Ansible does under the hood. Ask each participant for one automation failure they have lived through. Write the list on the board, and come back to it at the end of each day. -->

---

# How each module works

| Step | What happens |
|---|---|
| Theory | One idea on each slide, with a diagram when structure or order matters |
| Pitfall | A failure shown live, not only described |
| Lab | `start/` is broken or empty, `solution/` is the reference |
| Check | `verify.yml` tells you if the target has the expected state |

Three tracks use the same sources: Fundamentals (2 days), DevSecOps (2 days), Embedded Linux (1 day).

<!-- notes: The verify playbook of each lab fails on the start state and passes on the solution. Participants can therefore check their own work, and the trainer can check a whole room by asking for one command output. -->

---

# Lab topology

```mermaid
flowchart LR
  subgraph ws[Your workstation]
    control[control<br/>ansible-core 2.22]
  end
  subgraph mgmt[Network: mgmt]
    web[web1, web2, web3<br/>Debian 12]
    lb[lb1<br/>Debian 12]
    db[db1<br/>Rocky Linux 9]
    edge[edge1, edge2, edge3<br/>BusyBox, no Python]
    bao[bao<br/>OpenBao]
    bastion[bastion<br/>Debian 12]
  end
  subgraph isolated[Network: isolated]
    iso[iso1<br/>Debian 12]
  end
  control -->|SSH| web & lb & db
  control -->|SSH, raw only| edge
  control -->|HTTP API| bao
  control -->|SSH| bastion
  bastion -->|SSH| iso
```

*D00.1. Lab topology. Which hosts can the control node reach directly?*

<!-- notes: Everything runs in containers on one workstation. The Debian and Rocky Linux nodes run systemd as PID 1, so services, timers, and reboots behave as they do on a server. The edge nodes stand in for embedded devices: BusyBox, Dropbear, and no Python. The host iso1 has no route to the control node, and module M11 reaches it through the bastion. -->

---

# Start the lab

```console
$ make lab-up            # build the images, generate the keys, start the nodes
$ make lab-shell         # open a shell on the control node
$ ansible all -m ansible.builtin.ping
```

- Keys are generated on your machine, and Git ignores them
- `known_hosts` is filled in before the first connection: host key checking stays on
- `make lab-reset LAB=05` gives you clean nodes
- Edit on your workstation: each `make lab-*` command copies the files to `/course`
- `make lab-down` stops the lab, `make lab-clean` also removes its images

> **Security:** the lab nodes run with extra kernel capabilities, so that systemd works in a container. Do not reuse this compose file in production.

---

# What `ping` really tests

`ansible.builtin.ping` sends no ICMP packet. It succeeds only if:

1. SSH connects and authenticates, with a known host key
2. Ansible finds a Python interpreter on the target
3. The module payload is transferred and runs
4. The JSON result comes back and parses

```console
web1 | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

The edge nodes fail at step 2. That is expected: see module M23.

<!-- notes: A failed ping is therefore a diagnostic tool. "UNREACHABLE" points to step 1. A missing interpreter message points to step 2. "No start of json char found" points to step 4, often because a shell profile on the target prints text. -->

---

# Your first diagnosis

| Symptom | Layer | First command |
|---|---|---|
| `UNREACHABLE`, timeout | Network, DNS | `ssh -v host` |
| `Host key verification failed` | Trust | `ssh-keygen -F host` |
| `Permission denied (publickey)` | Authentication | `ssh -v host`, look for "Offering" |
| `python3: not found` | Interpreter | `ansible host -m raw -a 'command -v python3'` |
| `Missing sudo password` | Escalation | `ansible host -m raw -a 'sudo -n true'` |

> **Lab L00.** Start the lab, then find and fix the host that was broken on purpose.
