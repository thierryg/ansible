---
id: M26
title: Capstone project
goal: Combine the course into one reviewed delivery.
duration: 120
lab: L26
core_version: "2.22"
---

# Scenario

You deploy and operate a **secure device-management platform**.

```mermaid
flowchart LR
  subgraph edge[Devices, no Python]
    e1[edge1] & e2[edge2] & e3[edge3]
  end
  subgraph dmz[Gateways, hardened]
    g1[web1<br/>nginx]
    g2[web2<br/>nginx]
  end
  subgraph back[Back end]
    db[db1<br/>PostgreSQL]
    mon[lb1<br/>monitoring]
  end
  ctl[control] -->|SSH| g1 & g2 & db & mon
  ctl -->|SSH, raw| e1 & e2 & e3
  mon -->|HTTP checks| g1 & g2
```

*D26.1. Target platform. Which flows must the design allow, and which must it refuse?*

---

# Deliverables

| Deliverable | Acceptance criterion | Weight |
|---|---|---|
| Inventory and collection | No duplicated data, typed role interfaces | 20% |
| Idempotent deployment | The second run reports `changed=0` | 20% |
| Tests and pipeline | Lint `production` profile and Molecule pass | 20% |
| Security | No secret in clear text, signed content, hardening report | 20% |
| Operations | Rolling update and device rollback demonstrated | 20% |

Reuse your work from labs L05, L08, L13, L16, L19, L21, and L23. The purpose is **integration**, not new code.

---

# Plan for 105 minutes

| Time | Work |
|---|---|
| 0 to 10 | Read, split the work, agree on the names of groups and variables |
| 10 to 55 | Build: one person on servers, one on devices |
| 55 to 75 | Integrate: one `site.yml`, second run with `changed=0` |
| 75 to 90 | Inject a failure: the trainer breaks one element |
| 90 to 105 | Defense: 5 minutes for each pair |

<!-- notes: Failures to inject, one for each pair: stop nginx on one gateway, change sshd_config by hand, publish a bad device release, add a file to the signed project, or revoke the database lease. The pair must detect the failure with its own tools before it repairs it. -->

---

# Defense

Five minutes, without slides:

1. Show the second run: `changed=0`
2. Show how the injected failure was **detected**
3. Name the weakest point of your design, and what you would do with one more day
4. Answer one question on a design decision: why this owner for this variable, why this strategy, why this boundary

> **Remember:** a good answer names a trade-off. "Because it is best practice" is not an answer.
