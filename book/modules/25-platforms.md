---
id: M25
title: Automation platforms and event-driven operation
goal: Choose an operating model for a team.
duration: 45
lab: L25
core_version: "2.22"
---

# What a platform adds

| Need | Command line and CI | Platform |
|---|---|---|
| Run a playbook | Yes | Yes |
| Rights by person and by inventory | Through CI projects | RBAC |
| Use a credential without seeing it | Partly | Yes |
| Form for a user who does not know Git | No | Surveys |
| Schedule, API, history | CI features | Yes |
| Execution nodes in remote networks | Runners | Mesh |

If only engineers run your playbooks, and all of them use merge requests, a CI system is often enough.

---

# Components

```mermaid
flowchart LR
  user[User, API] --> gw[Gateway<br/>authentication, RBAC]
  gw --> ctl[Controller<br/>jobs, inventories, credentials]
  gw --> eda[Event-Driven<br/>rulebooks]
  gw --> hub[Automation hub<br/>collections, images]
  ctl --> db[(PostgreSQL)]
  ctl -->|Receptor mesh| hop[Hop node]
  hop --> ex1[Execution node<br/>site A]
  hop --> ex2[Execution node<br/>site B]
  ex1 --> t1[Managed nodes]
  ex2 --> t2[Managed nodes]
  hub -->|images| ex1 & ex2
```

*D25.1. Platform components. Which connections cross your network zones?*

<!-- notes: Receptor builds an overlay network between the nodes. A connection can be opened in either direction, so a site that accepts no incoming traffic can still host an execution node. Each execution node runs the jobs in execution environments. -->

---

# Options

| Product | License | Strength | Watch out for |
|---|---|---|---|
| Ansible Automation Platform | Subscription | Support, certified content, mesh | Price, footprint |
| AWX | Apache 2.0 | Same model, free | **No release since July 2024** |
| Semaphore UI | MIT | One binary, simple | Smaller ecosystem |
| CI only (GitLab, GitHub) | Varies | Already there, merge requests | No form, no RBAC by inventory |
| Rundeck | Apache 2.0, and commercial | Several tools, runbooks | Ansible is one plugin among others |

---

# AWX: a risk assessment

- Last release: 24.6.1, on July 2, 2024
- The README says that releases are **paused** during a large refactoring
- The development branch is active, but there is no versioned artifact with fixes

| Situation | Decision |
|---|---|
| New deployment | Choose another option |
| Existing installation | Isolate it, watch the vulnerabilities of its dependencies, plan the exit |
| "We build from the development branch" | You are the maintainer now: budget for it |

> **Version:** state in December 2026. Check the repository again before you decide.

---

# Selection

```mermaid
flowchart TD
  a{{Do people who do not<br/>know Git start jobs?}} -->|no| b{{More than one network<br/>zone or site?}}
  b -->|no| ci[CI system only]
  b -->|yes| ci2[CI system, one runner<br/>for each zone]
  a -->|yes| c{{Need vendor support<br/>or certified content?}}
  c -->|yes| aap[Ansible Automation Platform]
  c -->|no| d[Semaphore UI or Rundeck]
```

*D25.3. Platform selection. Which question matters most for your team?*

---

# Event-Driven Ansible

```yaml file=labs/L25-platforms/solution/rulebook.yml
- name: Repair services from monitoring alerts
  hosts: all
  sources:
    - ansible.eda.webhook:
        host: 0.0.0.0
        port: 5000
        token: "{{ webhook_token }}"
  rules:
    - name: Restart a known service on a known host
      condition: event.payload.alert == "service_down" and event.payload.service == "nginx"
      throttle:
        once_within: 5 minutes
        group_by_attributes:
          - event.payload.host
```

- **Source:** where events come from: webhook, Kafka, Alertmanager, journald
- **Condition:** a rule on the event, also over several events
- **Action:** `run_playbook`, `run_job_template`, `debug`, `set_fact`

---

# From alert to repair

```mermaid
sequenceDiagram
  autonumber
  participant M as Monitoring
  participant E as ansible-rulebook
  participant P as Playbook
  participant H as Host
  participant O as On-call engineer
  M->>E: webhook, authenticated
  Note over E: condition, rate limit
  alt within the limit
    E->>P: run, host from the event
    Note over P: check the host against the inventory
    P->>H: diagnose, restart
    P->>H: verify
    P->>O: report: repaired, with the cause
  else limit reached
    E->>O: page: the same repair keeps coming back
  end
```

*D25.2. Alert to remediation. What stops a restart loop?*

---

# Safe automatic repair

- **Allowlist:** which services, on which hosts, with which action
- **Rate limit:** one repair for each host in a period, then a person
- **Scope limit:** never more than one node of a cluster at the same time
- **Collect before you repair:** journal and state, or the cause is lost
- **Approval** for everything that destroys data
- **Kill switch:** one variable that stops all automatic actions

> **Security:** the payload of an event is untrusted input. If it chooses the host, the service, or a command, then whoever can send an event controls the fleet. Compare each value with a fixed list.

---

# Observability of the automation

| Signal | Question | Source |
|---|---|---|
| Events | What changed, where, who? | JSON callback (M14) |
| Metrics | Failure rate, duration, hosts never reached | Computed from the events |
| Traces | Why does it take 40 minutes? | OpenTelemetry callback |
| History | What did this host look like in May? | ARA, or the platform |

Three useful alerts: a host unreachable for 7 days, a playbook that changes something on **every** run, and drift on a security control.

---

# Governance

- **Owner** for each role and each inventory: `CODEOWNERS`
- **Review rule:** the owner of the target system approves, not only the author's team
- **Naming:** collections by domain, playbooks by result
- **Deprecation:** announce, warn at run time, remove in the next major version
- **AI assistants** write tasks quickly: the same review, lint, and tests apply to their code

> **Lab L25.** Restart a failed service from a webhook, with a rate limit and an audit record.
