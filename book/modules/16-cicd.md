---
id: M16
title: CI/CD and GitOps
goal: Move changes to production through a controlled pipeline.
duration: 60
lab: L16
core_version: "2.22"
---

# Repository strategies

| Strategy | Good for | Risk |
|---|---|---|
| Monorepo | Small team, one product | Everyone can change everything |
| One repository for each collection | Shared roles, versions | Many merge requests for one change |
| Separate inventory repository | Different access rights for data and code | Code and data versions must match |

A common result: collections in their own repositories with versions, and one deployment repository with the inventory, `requirements.yml`, and `site.yml`.

---

# End-to-end pipeline

<!-- talk -->

```mermaid
flowchart TD
  subgraph mr[Merge request]
    direction LR
    lint[Lint<br/>secrets scan] --> test[Unit tests<br/>Molecule] --> build[Build collection<br/>and image] --> sign[Sign<br/>SBOM]
  end
  subgraph main[Main branch]
    direction LR
    plan[Check mode<br/>on production] --> gate{{Approval}}
    gate -->|yes| apply[Apply in batches] --> verify[Verify]
    verify -->|failure| back[Revert and apply]
    gate -->|no| stop([Stop])
  end
  mr -->|review and merge| main
```

*D16.1. End-to-end pipeline. What exactly does the approver approve?*

<!-- notes: The approver reads the diff of the check mode run, not only the code. The artifact that was tested must be the one that is applied: same image digest, same commit. A pipeline that rebuilds between test and production tests something else. -->

---

# Check mode as a plan

| | `tofu plan` | `ansible-playbook --check --diff` |
|---|---|---|
| Based on | State file and API | Live hosts, now |
| Can be saved and applied exactly | Yes | **No** |
| Complete | Almost | Depends on each module |
| Later tasks see earlier changes | Yes | No |

- Use it to **review**, not as a guarantee
- `command` tasks are skipped: write `check_mode: false` on the read-only ones
- Shorten the time between plan and apply: hosts can change in between

---

# GitLab CI

```yaml file=labs/L16-cicd/solution/.gitlab-ci.yml
apply:
  stage: apply
  extends: .ansible
  script:
    - ./ci.sh apply
  environment:
    name: production
  resource_group: production
  rules:
    # ...
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
```

- `resource_group` is a lock: two pipelines never apply at the same time
- `environment` with protection rules decides **who** can press the button
- Every stage calls the same `ci.sh`: you can run it on your workstation

---

# GitHub Actions

```yaml file=labs/L16-cicd/solution/.github/workflows/deploy.yml
  apply:
    needs: plan
    if: github.ref == 'refs/heads/main'
    runs-on: [self-hosted, automation]
    environment: production
    concurrency:
      group: production
      cancel-in-progress: false
```

> **Security:** pin third-party actions to a full commit SHA. A tag can move, and the job has your credentials. Never use a self-hosted runner with `pull_request` events from forks: anyone could run code on it.

---

# Isolate the runner

- The runner that reaches production is a **control node**: module M18 applies
- One runner for each environment, with its own credentials
- Merge requests run on a runner that has **no** access to production
- One job, one new container: nothing survives between jobs
- Protected branch and protected environment: both, not one of them

---

# No static credentials: OIDC

<!-- talk -->

```mermaid
sequenceDiagram
  autonumber
  participant J as CI job
  participant G as CI server, OIDC issuer
  participant V as OpenBao or Vault
  participant H as Managed node
  J->>G: request an identity token
  G-->>J: signed JWT: project, branch, environment
  J->>V: login with the JWT
  V->>G: fetch the public keys
  Note over V: check signature, audience, branch, environment
  V-->>J: token, valid for 10 minutes
  J->>V: sign my SSH public key
  V-->>J: certificate, valid for 15 minutes
  J->>H: ansible-playbook over SSH
```

*D16.2. OIDC exchange. What can an attacker do with a stolen CI variable?*

<!-- notes: With this design there is no CI variable to steal: the job proves its identity, and receives credentials that expire in minutes. The role in the secrets manager must check the branch and the environment, not only the project. Otherwise a merge request from any branch gets the production credentials. -->

---

# Promotion between environments

```mermaid
stateDiagram-v2
  state "Before production" as before {
    direction LR
    Built --> Staging: automatic
    Staging --> Candidate: acceptance tests pass
  }
  state "In production" as live {
    direction LR
    Production --> Superseded: next version
    Production --> RolledBack: verification fails
  }
  [*] --> before: commit on main
  before --> live: approval in a change window
  before --> Rejected: tests fail
  live --> [*]
  Rejected --> [*]
```

*D16.3. Environment promotion. Which artifact changes between staging and production?*

<!-- notes: None. Only the inventory differs. The same image digest and the same collection version go through every state. If you need a branch for each environment, the code differs between them, and the staging tests lose their value. -->

---

# Rollback policy

| Situation | Action |
|---|---|
| Bad value in the inventory | Revert the commit, run the pipeline again |
| New version of an application | Switch back to the previous release directory or image |
| Package upgrade | Restore the snapshot: a downgrade is rarely supported |
| Database migration | Plan a forward fix: a revert can lose data |

> **Pitfall:** `git revert` does not undo what the reverted task created. If the commit added a user, the revert leaves the user on the hosts.

---

# Drift detection

```bash file=labs/L16-cicd/solution/ci.sh
drift)
  export ANSIBLE_CALLBACK_RESULT_FORMAT=json ANSIBLE_STDOUT_CALLBACK=ansible.posix.json
  ansible-playbook --check --diff site.yml > "$out/drift.json"
  drifted=$(jq '[.stats[].changed] | add' "$out/drift.json")
  echo "drift: $drifted task(s) out of the declared state"
  [ "$drifted" -eq 0 ] || exit 2
  ;;
```

- Run it each night on production, with an account that can only read if possible
- Alert first. Repair automatically only for settings where nobody makes emergency changes
- An empty report each day is evidence for the auditor

---

# Upgrades of Ansible itself

1. Read the porting guide of each version that you cross
2. Run the tests with the new version in a separate job, allowed to fail
3. Turn deprecations into errors when that job is green

```console
$ ANSIBLE_DEPRECATION_WARNINGS=1 ansible-playbook site.yml --check 2>&1 | tee run.log
$ ! grep -q 'DEPRECATION WARNING' run.log
```

4. Change the version in the execution environment, not on the machines
5. Appendix F lists what changed from 2.16 to 2.22

> **Lab L16.** Build a pipeline with a manual approval gate and a nightly drift report.
