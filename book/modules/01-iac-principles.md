---
id: M01
title: Infrastructure as Code principles
goal: Establish precise vocabulary and place Ansible in the tool landscape.
duration: 45
core_version: "2.22"
---

# From runbook to declared state

| | Runbook | Shell script | Infrastructure as Code |
|---|---|---|---|
| Describes | Steps for a person | Steps for a machine | The expected result |
| Second run | Depends on the person | Often breaks | Changes nothing |
| Review | Rare | Possible | Merge request |
| History | Wiki page | Git, if you are lucky | Git, tied to each run |
| Drift | Invisible | Invisible | Measurable |

Infrastructure as Code (IaC) means that versioned, reviewed, and tested files are the only path to production.

<!-- notes: The last point matters most. If people can still change production by hand, the files describe an intention and not the reality. IaC is a process as much as a tool. -->

---

# Declarative, imperative, and Ansible in between

<!-- talk -->

```yaml
# Declarative: the expected state
- name: Web server is installed
  ansible.builtin.package:
    name: nginx
    state: present
# Imperative: an action
- name: Rebuild the search index
  ansible.builtin.command: /opt/app/bin/reindex
```

- Each **module** is usually declarative: it compares, then acts
- A **playbook** is an ordered list: the order of the tasks is part of the meaning
- Ansible does not build a dependency graph, unlike Terraform or Puppet

<!-- notes: Calling Ansible "declarative" without this nuance leads to bugs. If you delete a task that installed a package, the package stays: nothing in Ansible remembers that it was there. You must declare the absence, with state: absent. -->

---

# Idempotence and convergence

<!-- talk -->

Idempotence: applying the change twice gives the same state as applying it once.

> f(f(x)) = f(x)

- **Idempotence** is a property of one operation
- **Convergence** is a property of repeated runs: each one moves the system closer to the target
- "No change reported" is a *symptom*, not a proof: `changed_when: false` hides a change

| Operation | Idempotent? |
|---|---|
| `mkdir -p /opt/app` | Yes |
| `echo "x" >> /etc/hosts` | No |
| `sed -i 's/a/ab/' file` | No |
| `apt-get upgrade -y` | No: the result depends on the date |

---

# The convergence loop

```mermaid
stateDiagram-v2
  [*] --> Observe
  Observe --> Compare: read the current state
  Compare --> InSync: no difference
  Compare --> Act: difference found
  Act --> Observe: change applied
  Act --> Failed: error
  InSync --> Drifted: manual change
  Drifted --> Observe: next run
  Failed --> Observe: fix, then run again
```

*D01.1. Convergence loop. What brings a drifted system back to its declared state?*

<!-- notes: Ansible has no permanent loop: something must start the next run. That can be a person, a CI schedule, or ansible-pull in a timer. Between two runs, drift is not visible. -->

---

# Configuration drift

- **Causes:** hotfix by hand, package upgrade, second tool on the same file, failed run
- **Detection:** scheduled run with `--check --diff`, compared with an empty result
- **Correction:** apply again, or adopt the change in the code

> **Remember:** repairing drift automatically can erase the emergency fix that keeps production alive. Decide for each class of setting: alert or repair.

<!-- notes: Module M16 builds a nightly drift report. Start with alerts only. Move to automatic repair for settings where the declared value is always right, such as the sshd configuration. -->

---

# Mutable or immutable

| | Mutable | Immutable |
|---|---|---|
| Change | Modify the running system | Replace it with a new image |
| Rollback | Apply the old code: not always complete | Boot the old image |
| Drift | Accumulates | Ends at each replacement |
| State | Stays in place | Must live elsewhere |
| Typical tool | Ansible on servers | Packer, containers, RAUC, Mender |

Ansible serves both models: it configures servers, and it builds images (modules M17 and M24). Embedded devices are often immutable with a small mutable data partition (module M23).

---

# Push and pull

```mermaid
flowchart TD
  subgraph push[Push: Ansible]
    direction LR
    c1[Control node] -->|SSH| t1[Target 1]
    c1 -->|SSH| t2[Target 2]
  end
  subgraph pull[Pull with an agent: Puppet]
    direction LR
    a1[Agent 1] -->|every 30 min| s1[Server]
    a2[Agent 2] -->|every 30 min| s1
  end
  subgraph gitpull[Pull without a server: ansible-pull]
    direction LR
    d1[Device and timer] -->|git clone| g1[(Git)]
  end
  push ~~~ pull ~~~ gitpull
```

*D01.2. Push and pull models. Who opens the connection, and who holds the credentials?*

<!-- notes: The direction of the connection decides the security model. In push mode, the control node holds keys to the whole fleet, so it is a tier-0 asset (module M18). In pull mode, each node needs read access to the code, and a compromised node can read whatever its repository contains. -->

---

# State file or live discovery

| | Terraform, OpenTofu | Ansible |
|---|---|---|
| Memory | State file | None |
| Compares | Code, state, and real API | Code and real host |
| Deletes what left the code | Yes | No: declare `state: absent` |
| Needs locking | Yes | Only against parallel runs |
| Secrets at rest | State file may hold them | Fact cache may hold them |

> **Pitfall:** removing a user from a list does not remove the account. Keep a `users_removed` list, or enumerate the accounts and compare.

---

# Tool positioning

![Chart that places Ansible, Puppet, Salt, OpenTofu, cloud-init, and NixOS by lifecycle phase and by model](../illustrations/D01.3-tool-positioning.svg)

*D01.3. Tool positioning. Which tool covers which phase of the life of a machine?*

<!-- notes: The tools overlap less than their marketing suggests. OpenTofu creates resources through an API and tracks them in a state file. cloud-init runs once, at first boot. Puppet and Salt keep an agent on the machine. NixOS builds the whole system from one description. Ansible covers configuration and orchestration, and reaches into both neighbors. -->

---

# When Ansible is the wrong tool

- **Create and delete cloud resources:** a tool with a state file does this better
- **React in milliseconds:** use an operator, an agent, or the service manager
- **Enforce state every minute on 20,000 hosts:** use an agent or `ansible-pull`
- **Run a container platform:** use the reconciliation loop of Kubernetes
- **Update a device that is offline 95% of the time:** let the device ask for updates
- **Complex logic in YAML:** write a module in Python, and test it

---

# IaC as a security control

- **Review:** four eyes on each change, before it reaches a host
- **Traceability:** who, what, when, and why, for each setting
- **Reproducibility:** rebuild a compromised host from known code
- **Least privilege:** people no longer need root on production
- **Evidence:** auditors read commits and reports, not screenshots

> **Security:** the same code gives root on the whole fleet to whoever can change it. Protect the repository as you protect the servers.

---

# Exercise: idempotent or not?

| # | Snippet |
|---|---|
| 1 | `useradd deploy` |
| 2 | `install -m 0644 app.conf /etc/app.conf` |
| 3 | `echo 'vm.swappiness=10' >> /etc/sysctl.conf` |
| 4 | `ln -s /opt/app-2 /opt/app` |
| 5 | `systemctl enable --now nginx` |
| 6 | `systemctl restart nginx` |
| 7 | `curl -o app.tgz https://example.com/latest.tgz` |
| 8 | `iptables -A INPUT -p tcp --dport 22 -j ACCEPT` |
| 9 | `nft -f /etc/nftables.conf` (starts with `flush ruleset`) |
| 10 | `chown -R app: /srv/app` |

<!-- notes: Answers. 1: no, the second run fails. 2: yes for the content, but the modification time changes each time. 3: no, it adds a line on each run. 4: no: if /opt/app points to a directory, the second run creates a link inside it. Use ln -sfn. 5: yes. 6: no: the state is the same, but the service is interrupted. 7: no, "latest" moves. 8: no, it adds a rule on each run. 9: yes. 10: yes for the ownership, and it is slow on large trees. -->
