---
id: M07
title: Flow control and error handling
goal: Write playbooks that fail safely.
duration: 75
lab: L07
core_version: "2.22"
---

# Conditions and loops together

```yaml
- name: Create the active accounts
  ansible.builtin.user:
    name: "{{ item.name }}"
    groups: "{{ item.groups | default([]) }}"
  loop: "{{ users }}"
  when: item.state == 'present'
  loop_control:
    label: "{{ item.name }}"
```

- `when` is evaluated **for each item**, after the loop list is computed
- To skip the whole loop when the list may be undefined: `loop: "{{ users | default([]) }}"`
- A list under `when` is a logical AND
- `label` keeps the output short, and keeps secrets of the item off the screen

---

# Retry until it works

```yaml
- name: Wait for the cluster to be healthy
  ansible.builtin.uri:
    url: https://db.example.com/health
  register: health
  until: health.json.status | default('') == 'green'
  retries: 30
  delay: 10
```

- The number of attempts is `retries` + 1, and the task fails after the last one
- Always write a `default` in `until`: the first answers may have no JSON
- Do not use a retry to hide a race condition that you can remove

---

# Say what success means

```yaml
- name: Apply the database migrations
  ansible.builtin.command: /opt/app/bin/migrate
  register: migrate
  changed_when: "'0 migrations applied' not in migrate.stdout"
  failed_when:
    - migrate.rc != 0
    - "'already locked' not in migrate.stderr"
```

- `changed_when: false` is for commands that only read
- A list under `failed_when` is a logical AND

> **Version:** a module that returns a non-zero `rc` without `failed` still counts as failed. This inference gives a deprecation warning in 2.22, and its removal is announced for 2.24. Built-in `command` sets `failed` itself, so only custom modules must change.

---

# Block, rescue, always

<!-- talk -->

```mermaid
stateDiagram-v2
  [*] --> Block
  Block --> Always: all tasks pass
  Block --> Rescue: a task fails
  Rescue --> Always: rescue passes, host is rescued
  Rescue --> AlwaysF: rescue fails
  Always --> Continue
  AlwaysF --> HostFailed
  state "Always" as AlwaysF
  Continue --> [*]
  HostFailed --> [*]
```

*D07.1. Block, rescue, always. When does the host continue with the next task?*

<!-- notes: After a successful rescue, the host is no longer failed: the play continues and the exit code of ansible-playbook is 0. If the pipeline must see the failure, end the rescue section with ansible.builtin.fail. -->

---

# Deployment with rollback

```yaml file=labs/L07-flow-control/solution/deploy.yml
- name: Deploy with rollback
  block:
    - name: Point the link to the new release
      ansible.builtin.file:
        src: "/opt/app/releases/{{ release }}"
        dest: /opt/app/current
        state: link
    - name: The new release is healthy
      ansible.builtin.command: /opt/app/current/health
      changed_when: false
  rescue:
    - name: Point the link back to the previous release
      ansible.builtin.file:
        src: "{{ previous.stat.lnk_source }}"
        dest: /opt/app/current
        state: link
    - name: Report the failure
      ansible.builtin.fail:
        msg: "{{ release }} failed at '{{ ansible_failed_task.name }}': rolled back"
```

<!-- notes: Both variables ansible_failed_task and ansible_failed_result exist only inside rescue. The switch of a symbolic link is atomic, so the rollback is as short as the deployment. Compare this with a rollback that copies files back: it can fail halfway for the same reason as the deployment, for example a full disk. -->

---

# Preflight checks

```yaml
- name: The target can receive the release
  ansible.builtin.assert:
    that:
      - ansible_facts['memtotal_mb'] >= 1024
      - ansible_facts['distribution'] == 'Debian'
      - release is match('^\d+\.\d+\.\d+$')
    fail_msg: "Preflight failed on {{ inventory_hostname }}"
    quiet: true
```

- Fail before the first change, not in the middle
- With `any_errors_fatal: true` on a preflight play, one bad host stops the whole run
- Each condition must return a boolean

---

# What a failure touches

| Mechanism | Scope |
|---|---|
| A task fails | This host leaves the play |
| `any_errors_fatal` | All hosts stop after the current task |
| `max_fail_percentage` | The batch, then the play |
| `ignore_errors` | The task counts as `ignored`, and the host continues |
| `ignore_unreachable` | The same for a lost connection |
| `meta: end_host`, `end_batch`, `end_play` | Controlled exit, without an error |
| `meta: clear_host_errors` | Brings failed hosts back |

> **Pitfall:** `ignore_errors: true` hides *every* failure, also the ones you did not think of. Prefer a precise `failed_when`.

---

# Canary rollout

```mermaid
flowchart TD
  a[Deploy to 1 canary] --> b{{Healthy after<br/>5 minutes?}}
  b -->|no| r[Roll back the canary] --> stop([Stop and alert])
  b -->|yes| c[Deploy to 25%]
  c --> d{{Failures above<br/>max_fail_percentage?}}
  d -->|yes| r2[Stop: 75% still run<br/>the old version] --> stop
  d -->|no| e[Deploy to 100%] --> f([Done])
```

*D07.3. Canary rollout decision. Which mechanism limits the damage at each step?*

---

# Commit-confirm: do not lock yourself out

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant C as Control node
  participant T as Target
  participant W as systemd timer on the target
  C->>T: Save the current ruleset
  C->>W: Arm rollback in 60 s
  C->>T: Load the new ruleset
  alt New SSH connection works
    C->>T: Reconnect
    C->>W: Cancel the rollback
    C->>T: Make the ruleset persistent
  else Connection is lost
    W->>T: Restore the saved ruleset
    C->>T: Reconnect after the rollback, report the failure
  end
```

*D07.2. Commit-confirm firewall change. Who restores the access when the control node cannot?*

<!-- notes: Network equipment has had this feature for a long time: commit confirmed. The key point is that the rollback is armed on the target before the risky change, so that it does not depend on the connection. Reset the SSH connection before the test, otherwise the existing master connection survives and hides the problem. -->

---

# Arm, change, reconnect, confirm

```yaml file=labs/L07-flow-control/solution/firewall.yml
- name: Arm the rollback on the target
  ansible.builtin.command:
    argv:
      - systemd-run
      - --unit=nft-rollback
      - "--on-active={{ confirm_timeout }}s"
      - --timer-property=AccuracySec=1s
      - /usr/sbin/nft
      - --file=/etc/nftables.saved
  changed_when: true
- name: Load the new ruleset
  ansible.builtin.command: nft -f /etc/nftables.new
  changed_when: true
- name: Drop the current SSH connection
  ansible.builtin.meta: reset_connection
- name: A new connection works
  ansible.builtin.wait_for_connection:
    timeout: 15
- name: Cancel the rollback
  ansible.builtin.systemd_service:
    name: nft-rollback.timer
    state: stopped
```

> **Pitfall:** a systemd timer has an accuracy of **one minute** by default. Without `AccuracySec=1s`, the rollback can come 60 seconds late.

---

# Resume after a failure

| Option | Use |
|---|---|
| Run the whole playbook again | Best answer when the code is idempotent |
| `--limit @site.retry` | Only the failed hosts, if `retry_files_enabled` is on |
| `--start-at-task "Name"` | While you develop: skips variables set by earlier tasks |
| `--step` | Confirm each task |
| `debugger: on_failed` | Inspect, change a variable, and try the task again |

If you need `--start-at-task` in production, the playbook is not idempotent. Fix that first.

---

# Pitfalls

- `ignore_errors` hides real failures
- `rescue` leaves a half-applied change: test the rescue path too
- A successful rescue gives exit code 0: the pipeline believes that all is well
- A loop over `package`: one transaction for each item. Pass the list
- `until` without `register`, or with a condition that raises an error
- `any_errors_fatal` is not a rollback: hosts already changed stay changed

> **Lab L07.** Apply a faulty nftables policy that rolls itself back when connectivity is lost.
