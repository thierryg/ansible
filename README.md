# Infrastructure as Code with Ansible

Advanced technical presentation and training: internals, DevSecOps, and embedded Linux.

| Item | Value |
|---|---|
| Audience | Embedded Linux, system, security, and DevSecOps engineers |
| Level | Advanced. Linux, SSH, Git, YAML, and basic Python are assumed |
| Training format | 5 days, 27 modules, 423 slides with the appendices, 47% hands-on |
| Talk format | 2 h, 29 slides, taken from the same sources |
| Language | US English |
| Sources | Markdown, with Mermaid diagrams and SVG illustrations: 83 figures |
| Outputs | Slides (PDF, 16:9) and handbook (PDF, A4) with the speaker notes |
| Baseline | ansible-core 2.22, `ansible` community package 15.x |

## Quick start

```console
$ make setup            # Python environment and Mermaid CLI. Needs Python 3.11+, Node.js, Chrome or Chromium
$ make pdf              # build/slides.pdf, build/handbook.pdf, build/slides-talk.pdf
$ make pdf-docker       # the same, with only Docker on your machine
$ make lab-up           # build and start the lab platform. Needs Docker with Compose
$ make lab-reset LAB=05 # clean nodes for one lab
$ make help             # all the targets
```

## Contents

1. [Learning outcomes](#1-learning-outcomes)
2. [Version baseline](#2-version-baseline)
3. [Course map and schedule](#3-course-map-and-schedule)
4. [Detailed module plan](#4-detailed-module-plan)
5. [Appendices](#5-appendices)
6. [Diagrams and illustrations](#6-diagrams-and-illustrations)
7. [Lab platform](#7-lab-platform)
8. [Repository layout](#8-repository-layout)
9. [Authoring conventions](#9-authoring-conventions)
10. [PDF converter](#10-pdf-converter)
11. [Quality gates](#11-quality-gates)
12. [Original course](#12-original-course)
13. [References](#13-references)

## 1. Learning outcomes

By the end of the course, a participant can:

- Explain what happens between `ansible-playbook site.yml` and a changed file on a target, down to the process, SSH channel, and JSON payload
- Predict variable resolution, templating, and handler behavior without trial and error
- Design roles and collections with typed interfaces, semantic versioning, and automated tests
- Write idempotent modules and plugins in Python that support check mode and diff mode
- Profile a slow run and choose the right fix: pipelining, facts, forks, strategy, or `async`
- Threat-model an automation platform, and protect its secrets, content supply chain, and privileges
- Enforce and audit a hardening baseline, including drift detection and evidence
- Automate constrained targets: no Python, BusyBox, Dropbear, read-only root, A/B updates
- Run Ansible in CI/CD through signed, reproducible execution environments

## 2. Version baseline

Checked in December 2026. Check this table again before each session.

| ansible-core | GA | End of life | Control node Python | Target Python | Community package |
|---|---|---|---|---|---|
| **2.22 (baseline)** | Nov 2026 | May 2028 | 3.13 to 3.15 | 3.9 to 3.15 | 15.x |
| 2.21 | May 2026 | Nov 2027 | 3.12 to 3.14 | 3.9 to 3.14 | 14.x |
| 2.20 | Nov 2025 | May 2027 | 3.12 to 3.14 | 3.9 to 3.14 | 13.x |
| 2.16 (legacy reference) | Nov 2023 | Reached | 3.10 to 3.12 | 2.7, 3.6 to 3.12 | 9.x |

Consequences for the course:

- The control node needs Python 3.13 or later. The labs run it in a container, so your distribution does not matter
- Targets with Python 3.6, such as the platform Python of RHEL 8, are out of range: see M03
- Templating changed in 2.19 (data tagging, template trust): see M06 and M10
- Secret masking is new in 2.22, and the semantics of `no_log` changed: see M19
- AWX has shipped no release since 24.6.1 (July 2024): M25 treats it as a risk assessment

## 3. Course map and schedule

```mermaid
flowchart LR
  p1[Part I<br/>Foundations<br/>M00 to M03] --> p2[Part II<br/>Core language<br/>M04 to M09]
  p2 --> p3[Part III<br/>Internals, extension<br/>M10 to M14]
  p2 --> p4[Part IV<br/>Quality, delivery<br/>M15 to M17]
  p4 --> p5[Part V<br/>Security<br/>M18 to M21]
  p3 --> p6[Part VI<br/>Target domains<br/>M22 to M25]
  p5 --> cap([M26<br/>Capstone])
  p6 --> cap
  p2 -.->|minimum prerequisite| p5
  p2 -.->|minimum prerequisite| p6
```

| Module | Title | Slides | Total (min) | Lab (min) | Slides in talk |
|---|---|---|---|---|---|
| | **Day 1: foundations and first automation** | | | | |
| [M00](book/modules/00-introduction.md) | Course introduction and lab bootstrap | 7 | 30 | 20 |  |
| [M01](book/modules/01-iac-principles.md) | Infrastructure as Code principles | 13 | 45 | 0 | 2 |
| [M02](book/modules/02-architecture.md) | Ansible architecture | 14 | 60 | 15 | 4 |
| [M03](book/modules/03-toolchain.md) | Installation, configuration, and toolchain | 12 | 60 | 30 |  |
| [M04](book/modules/04-inventory.md) | Inventory engineering | 16 | 90 | 45 |  |
| [M05](book/modules/05-playbooks.md) | Playbooks and execution semantics | 17 | 105 | 50 | 2 |
| | **Day 2: language mastery and engine** | | | | |
| [M06](book/modules/06-variables.md) | Variables, facts, and Jinja2 | 20 | 105 | 45 | 3 |
| [M07](book/modules/07-flow-control.md) | Flow control and error handling | 13 | 75 | 35 | 2 |
| [M08](book/modules/08-roles.md) | Role design | 12 | 75 | 40 |  |
| [M09](book/modules/09-collections.md) | Collections and content distribution | 10 | 45 | 20 |  |
| [M10](book/modules/10-engine.md) | Execution engine internals | 17 | 90 | 30 | 1 |
| | **Day 3: extension, performance, and tests** | | | | |
| [M11](book/modules/11-connections.md) | Connections and privilege escalation | 14 | 60 | 25 | 1 |
| [M12](book/modules/12-performance.md) | Performance and scale | 12 | 75 | 40 | 2 |
| [M13](book/modules/13-modules.md) | Writing modules | 17 | 100 | 55 | 1 |
| [M14](book/modules/14-plugins.md) | Writing plugins | 14 | 70 | 35 |  |
| [M15](book/modules/15-testing.md) | Testing strategy | 15 | 85 | 45 | 1 |
| | **Day 4: delivery and security** | | | | |
| [M16](book/modules/16-cicd.md) | CI/CD and GitOps | 12 | 60 | 25 | 2 |
| [M17](book/modules/17-execution-environments.md) | Execution environments | 9 | 45 | 20 |  |
| [M18](book/modules/18-threat-model.md) | Threat model and controller hardening | 14 | 60 | 15 | 2 |
| [M19](book/modules/19-secrets.md) | Secrets management | 15 | 80 | 40 | 2 |
| [M20](book/modules/20-supply-chain.md) | Content supply chain security | 13 | 55 | 20 | 1 |
| [M21](book/modules/21-hardening.md) | Hardening and compliance as code | 15 | 90 | 45 |  |
| | **Day 5: target domains and capstone** | | | | |
| [M22](book/modules/22-linux-systems.md) | Linux system engineering | 15 | 85 | 40 | 1 |
| [M23](book/modules/23-embedded.md) | Embedded Linux and device fleets | 18 | 90 | 40 | 2 |
| [M24](book/modules/24-provisioning.md) | Provisioning, cloud, and containers | 9 | 50 | 20 |  |
| [M25](book/modules/25-platforms.md) | Automation platforms and event-driven operation | 11 | 45 | 15 |  |
| [M26](book/modules/26-capstone.md) | Capstone project | 5 | 120 | 105 |  |

Total: 1950 min, with 915 min of labs. The slide counts include the title slide of each module.

| Track | Duration | Modules | Build |
|---|---|---|---|
| Fundamentals | 2 days | M00 to M09 | `--track fundamentals` |
| DevSecOps | 2 days, for current Ansible users | M12, M15 to M21 | `--track devsecops` |
| Embedded Linux | 1 day, for current Ansible users | M11, M13, M22, M23 | `--track embedded` |
| Talk | 2 h | Slides marked `talk` | `--track talk` |

## 4. Detailed module plan

Each module lists its goal, its topics, its figures, its lab, and the pitfalls to demonstrate. The question in a caption is the one that the figure answers.

### Part I: Foundations

#### M00. Course introduction and lab bootstrap

**Goal:** every participant has a working lab before the theory starts.

- Audience check, objectives, conventions, and evaluation method
- Lab topology, credentials, and reset procedure
- make lab-up, smoke test with ansible all -m ansible.builtin.ping
- What ping really tests: SSH, Python discovery, and a JSON round trip

**Figures:**

- D00.1 (component): Lab topology. Which hosts can the control node reach directly?

**Lab [L00](labs/L00-bootstrap/README.md):** start the lab, then find and fix the host that was broken on purpose.

#### M01. Infrastructure as Code principles

**Goal:** establish precise vocabulary and place Ansible in the tool landscape.

- From runbooks and shell scripts to declared state
- Declarative and imperative models, and why Ansible is a hybrid
- Idempotence and convergence: f(f(x)) = f(x), and where it fails in practice
- Configuration drift: causes, detection, correction
- Mutable and immutable infrastructure
- Push and pull models, with and without an agent
- State file (Terraform, OpenTofu) compared with live state discovery (Ansible)
- Comparison: Ansible, Puppet, Salt, Terraform/OpenTofu, cloud-init, NixOS
- When Ansible is the wrong tool
- IaC as a security control: review, traceability, reproducibility

**Figures:**

- D01.1 (state): Convergence loop. What brings a drifted system back to its declared state?
- D01.2 (component): Push and pull models. Who opens the connection, and who holds the credentials?
- D01.3 (illustration): Tool positioning. Which tool covers which phase of the life of a machine?

**Lab:** none. Group exercise: classify ten shell snippets as idempotent or not.

**Pitfalls:** echo >> file, command without creates, "idempotent" confused with "no change reported".

#### M02. Ansible architecture

**Goal:** build the mental model that every later module uses.

- ansible-core, the community package, and Red Hat Ansible Automation Platform
- Control node, managed node, inventory, module, plugin, playbook, collection
- Modules run on the target; plugins run on the control node
- Action plugins as the control-side half of template, copy, and others
- Object model: playbook, play, block, task, handler, role
- Life of a task in ten steps, as a high-level view before M10
- Fully qualified collection names and content resolution
- Trust boundaries, introduced here and developed in M18

**Figures:**

- D02.1 (component): Components. Which code runs on which side of the SSH connection?
- D02.2 (class): Playbook object model. What contains what once the YAML is loaded?
- D02.3 (sequence): One task over SSH. How many processes take part in one task on one host?
- D02.4 (object): Object view of a small `site.yml`. Which objects does the engine create for two tasks?

**Lab [L02](labs/L02-architecture/README.md):** run one task with full verbosity, and match each log line to a step of diagram D02.3.

#### M03. Installation, configuration, and toolchain

**Goal:** produce a reproducible control node.

- Install paths: pipx, uv, virtual environment, distribution package, container
- Pin ansible-core and collections separately
- Support matrix: control node Python and target Python are two different constraints
- Older targets: upgrade Python, isolate a legacy execution environment, or use raw
- ansible.cfg search order, and why it is ignored in a world-writable directory
- ansible-config dump --only-changed, ansible-config init
- ansible-doc, ansible-console, ansible-inventory, ansible-navigator
- ansible-dev-tools: ansible-creator, ansible-lint, Molecule, pytest-ansible, tox-ansible
- Editor setup: language server, YAML schema, on-save lint
- Annotated reference ansible.cfg for the course

**Figures:**

- D03.1 (flowchart): Configuration file search. Which single file does Ansible read?
- D03.2 (component): Toolchain. Which tool acts at which step between an idea and a release?

**Lab [L03](labs/L03-toolchain/README.md):** pin the toolchain, then find which source set each option that is not at its default value.

**Pitfalls:** mixing distribution and pip packages, unpinned collections, a stray ~/.ansible.cfg.

### Part II: Core language

#### M04. Inventory engineering

**Goal:** model a real fleet without duplicated data.

- INI and YAML formats, ranges, groups, children, all and ungrouped
- Design by function, location, environment, and hardware
- group_vars and host_vars layout, and separation by environment
- Host patterns: union, intersection, exclusion, regular expressions, --limit
- Group priority and merge order
- Inventory plugins and inventory scripts
- ansible.builtin.constructed: groups derived from facts and variables
- Dynamic sources: cloud APIs, NetBox, libvirt, custom CMDB
- Inventory caching
- add_host, group_by, and in-memory inventory
- Inventory as an attack surface: ansible_connection and ansible_*_interpreter injection

**Figures:**

- D04.1 (object): Group hierarchy of one host. Which value of `ntp_servers` does `web1` get?
- D04.2 (sequence): Inventory loading. Which plugin reads which source, and in which order?
- D04.3 (class): Inventory classes. Where is a variable stored: on the host or on the group?

**Lab [L04](labs/L04-inventory/README.md):** merge a static YAML file with a dynamic source, then derive groups with `constructed`.

**Pitfalls:** INI type coercion, one host in sibling groups with conflicting values, production and staging in one file.

#### M05. Playbooks and execution semantics

**Goal:** know exactly what runs, where, and in which order.

- Play anatomy and order: pre_tasks, roles, tasks, post_tasks, handler flushes
- Task keywords, module arguments, and keyword inheritance
- Result states: ok, changed, skipped, failed, unreachable, rescued, ignored
- Handlers: notify, listen, deduplication, execution order, flush_handlers
- Host order, serial, max_fail_percentage, any_errors_fatal
- delegate_to, delegate_facts, run_once, local_action, throttle
- import_* (static) and include_* (dynamic): tags, loops, and handler visibility
- Tags: inheritance, always, never, and when tags are a design smell
- Check mode and diff mode: guarantees and limits
- Core modules: copy, template, lineinfile, blockinfile, package, service, systemd_service, user, file
- command, shell, raw, and script: selection rules

**Figures:**

- D05.1 (sequence): Play timeline. At which three points do handlers run?
- D05.2 (state): Task result states. After which states does the host continue?
- D05.3 (flowchart): Static and dynamic reuse. When must you use `include_*`?
- D05.4 (illustration): Rolling batches with `serial: [1, 3, 6]`. How many hosts are at risk if batch 1 fails?

**Lab [L05](labs/L05-playbooks/README.md):** deploy a reverse proxy on `lb1` and two backends on `web1` and `web2`, with a rolling update behind a health check.

**Pitfalls:** handlers lost after a failure, run_once combined with serial, lineinfile used to manage a whole file.

#### M06. Variables, facts, and Jinja2

**Goal:** make variable resolution predictable.

- The full precedence list, with a rule of thumb: few levels, one owner per variable
- Scope: global, play, host, block, task
- set_fact, register, vars_files, include_vars, vars_prompt, --extra-vars
- Facts: collection, gather_subset, custom facts in /etc/ansible/facts.d, ansible_facts namespace
- Magic variables: hostvars, groups, inventory_hostname, ansible_play_hosts
- Lazy evaluation and its consequences
- Filters, tests, and lookups: three plugin types, two execution contexts
- Data transformation: map, selectattr, combine, dict2items, json_query
- default, omit, mandatory, undef
- Templates: whitespace control, macros, validate:, and managed-file headers
- Native types, and strict boolean conditionals since 2.19
- Data tagging: origin tracking and trusted templates
- Template injection: how it worked, what tagging mitigates, and what stays exposed

**Figures:**

- D06.1 (illustration): Precedence stack. Which source wins when two of them define the same variable?
- D06.2 (sequence): Lazy resolution. When is a variable that refers to another one computed?
- D06.3 (flowchart): Trust propagation. Why does `{{ ... }}` in a fact no longer run?
- D06.4 (class): Variable classes. Which object merges, and which one renders?

**Lab [L06](labs/L06-variables/README.md):** predict 12 precedence cases before you run them, then generate a validated HAProxy configuration.

**Pitfalls:** when: "{{ var }}", hash_behaviour=merge, unquoted yes and 0644, --extra-vars strings used as booleans.

#### M07. Flow control and error handling

**Goal:** write playbooks that fail safely.

- when, combined conditions, and evaluation order with loops
- loop, loop_control, until, retries, delay
- failed_when, changed_when, ignore_errors, ignore_unreachable
- block, rescue, always, ansible_failed_task, ansible_failed_result
- assert and fail as preflight checks
- Failure inferred from a non-zero rc: deprecated behavior and migration
- Patterns: canary, circuit breaker, transactional change with rollback
- Remote access safety: commit-confirm for SSH and firewall changes
- Resuming: --start-at-task, --step, and why idempotence is better

**Figures:**

- D07.1 (state): Block, rescue, always. When does the host continue with the next task?
- D07.2 (sequence): Commit-confirm firewall change. Who restores the access when the control node cannot?
- D07.3 (flowchart): Canary rollout decision. Which mechanism limits the damage at each step?

**Lab [L07](labs/L07-flow-control/README.md):** apply a faulty nftables policy that rolls itself back when connectivity is lost, and a faulty release that rolls back too.

**Pitfalls:** ignore_errors hiding real failures, rescue leaving a half-applied change, slow loops over package.

#### M08. Role design

**Goal:** treat a role as a component with a public API.

- Directory structure and load order
- defaults as the public interface, vars as internal constants
- meta/argument_specs.yml: typed and documented input validation
- Naming, variable prefixes, and avoidance of global side effects
- Multi-platform support: OS-specific variables with first_found
- Dependencies in meta/main.yml, and when composition is better
- tasks_from, public, allow_duplicates
- Patterns: install, configure, service; thin wrapper roles; profile and role
- Anti-patterns: the "god role", when cascades, hidden become

**Figures:**

- D08.1 (class): A role as a component. What can a user of the role rely on?
- D08.2 (sequence): Load order of a role. When is a wrong argument detected?
- D08.3 (component): Profile and role layering. Where do the decisions of your site live?

**Lab [L08](labs/L08-roles/README.md):** refactor a long playbook into an SSH server role with argument specifications.

#### M09. Collections and content distribution

**Goal:** package, version, and distribute automation content.

- Collection anatomy: galaxy.yml, plugins/, roles/, playbooks/, meta/runtime.yml
- FQCN resolution, action groups, redirects, deprecations
- requirements.yml: Galaxy, Git, URL, and private sources
- Semantic versioning and compatibility policy
- ansible-galaxy collection build, install, verify, download
- Private distribution: Galaxy NG, Automation Hub, Artifactory, Git tags
- Offline and air-gapped installation
- Changelogs with antsibull-changelog, documentation with antsibull-docs

**Figures:**

- D09.1 (illustration): Collection structure. Which directories run on the control node?
- D09.2 (flowchart): Name resolution. How can a file in your repository replace `copy`?
- D09.3 (sequence): Air-gapped promotion. At which step does the content become trusted?

**Lab [L09](labs/L09-collections/README.md):** package a role as a collection, and install it with no network access.

### Part III: Internals and extension

#### M10. Execution engine internals

**Goal:** read the ansible-core source with confidence.

- Source tree tour: cli, executor, playbook, plugins, module_utils, vars, template
- PlaybookExecutor, PlayIterator, TaskQueueManager
- Strategy plugins: linear, free, host_pinned, debug
- WorkerProcess and TaskExecutor: process model, forks, inter-process queue
- Result processing: register, notify, facts, callbacks
- ActionBase._execute_module and remote temporary files
- AnsiballZ: ZIP payload, module respawn, ANSIBLE_KEEP_REMOTE_FILES, explode and execute
- Interpreter discovery
- async: wrapper process, job file, polling, async_status
- Module JSON protocol, invalid output, and warnings
- Data tagging in the serialization layer
- Debug tools: ANSIBLE_DEBUG, debugpy, strace, py-spy

**Figures:**

- D10.1 (class): Engine classes. Which object lives in the main process, and which one in a worker?
- D10.2 (sequence): Call chain of one task. Where are `failed_when` and `changed_when` evaluated?
- D10.3 (component): Process and queue model. What limits the number of parallel tasks?
- D10.4 (state): PlayIterator host states. How does the engine know which task is next for a host?
- D10.5 (illustration): AnsiballZ payload. What travels over SSH for one module?
- D10.6 (sequence): Async lifecycle. What survives if the SSH connection is lost during the job?

**Lab [L10](labs/L10-engine/README.md):** extract an AnsiballZ payload on a target, modify it, and run it by hand.

#### M11. Connections and privilege escalation

**Goal:** control the transport and the privilege path.

- Connection plugins: ssh, local, psrp, winrm, podman, network_cli, httpapi
- OpenSSH integration: ControlMaster, ControlPersist, ssh_args
- Bastions with ProxyJump, SSH certificates, FIDO2 keys, agent forwarding risks
- File transfer methods: sftp, scp, piped
- Host key verification: why it stays on, and how to distribute known_hosts
- become methods: sudo, su, doas, runas, machinectl
- Unprivileged become to another unprivileged user: ACLs and temporary file exposure
- Pipelining and requiretty
- Least privilege with sudo: why command allowlists fit poorly with Ansible modules

**Figures:**

- D11.1 (sequence): Bastion and SSH multiplexing. What can the bastion read?
- D11.2 (flowchart): Privilege transition and temporary files. Why does `become_user: postgres` need the `acl` package?
- D11.3 (class): ConnectionBase hierarchy. Which three methods must a new transport implement?

**Lab [L11](labs/L11-connections/README.md):** reach an isolated host through a bastion, with a short-lived SSH certificate.

**Pitfalls:** host_key_checking = False, forwarded agents on shared bastions, NOPASSWD: ALL for a shared account.

#### M12. Performance and scale

**Goal:** measure first, then optimize.

- Cost model: SSH setup, payload transfer, Python startup, module work, result processing
- Profiling callbacks: timer, profile_tasks, profile_roles
- Pipelining, SSH multiplexing, and forks
- Fact cost: gather_facts: false, subsets, smart gathering, cache backends
- Strategies, throttle, and serial interactions
- async with poll: 0 for long or parallel work
- Loop reduction: list arguments, templates instead of repeated edits, synchronize
- Control node sizing: CPU, memory for each fork, file descriptors
- Horizontal scale: inventory sharding, ansible-pull, automation mesh
- Third-party strategies such as Mitogen: benefits, deprecation status, and support risk

**Figures:**

- D12.1 (illustration): Order of magnitude of one small task at 20 ms of network latency. Which part does pipelining remove?
- D12.2 (illustration): `linear` and `free` timelines. Which hosts wait, and for how long?
- D12.3 (flowchart): Tuning decision tree. What do you change first?

**Lab [L12](labs/L12-performance/README.md):** profile a slow playbook on 20 hosts, apply one change at a time, and record each gain.

#### M13. Writing modules

**Goal:** deliver a production-grade module.

- When to write a module instead of a role or command
- AnsibleModule: argument_spec, constraints, supports_check_mode
- Structure: read state, compare, apply, report
- Idempotence, check mode, diff, and accurate changed
- run_command, atomic_move, file attribute helpers
- Error reporting: fail_json, warnings, deprecations, exceptions
- no_log and ansible.module_utils.secrets in 2.22
- DOCUMENTATION, EXAMPLES, RETURN
- Shared code in module_utils, and optional dependencies with missing_required_lib
- _info modules compared with facts modules
- Non-Python modules: compiled Go or Rust binaries for targets without Python
- Security: no shell=True, path validation, temporary files, TOCTOU races

**Figures:**

- D13.1 (class): Module structure. Which part can you test without a target?
- D13.2 (flowchart): Idempotent module algorithm. Where does check mode leave the normal path?
- D13.3 (sequence): Check mode and diff exchange. Who formats the difference for the user?

**Lab [L13](labs/L13-modules/README.md):** write `uboot_env`, which manages U-Boot environment variables, with check mode, diff mode, and unit tests.

#### M14. Writing plugins

**Goal:** extend the control side safely.

- Plugin types and selection criteria
- Loader, search paths, documentation fragments, configuration options
- Filter and test plugins: pure functions first
- Lookup plugins: runtime data and secrets
- Callback plugins: structured JSON logs, metrics, OpenTelemetry traces
- Inventory plugins: parsing, caching, constructed support
- Action plugins: a control-side step paired with a module
- Connection plugins: serial console example
- secret: true plugin options in 2.22

**Figures:**

- D14.1 (class): Plugin class hierarchy. Which plugins can declare configuration options?
- D14.2 (sequence): Plugin call points. Which plugins run in a worker, and which in the main process?

**Lab [L14](labs/L14-plugins/README.md):** write a callback that emits JSON events to a SIEM without leaking secrets.

### Part IV: Quality and delivery

#### M15. Testing strategy

**Goal:** apply the right test at the right level.

- Test pyramid: syntax, lint, unit, sanity, integration, acceptance
- yamllint and ansible-lint profiles, from min to production
- Custom lint rules, and justified use of # noqa
- Molecule: create, prepare, converge, idempotence, verify, destroy
- Ansible-native scenarios with rootless Podman and systemd
- Parallel scenarios with --workers
- ansible-test: sanity, units, integration
- pytest-ansible, tox-ansible, and testinfra
- Test matrix: distribution, Python, and ansible-core version
- When a container is not enough: kernel, bootloader, storage, SELinux
- Coverage limits and risk-based test selection

**Figures:**

- D15.1 (illustration): Test pyramid. At which level is a wrong file mode the cheapest to find?
- D15.2 (state): Molecule life cycle. Which step proves idempotence?
- D15.3 (flowchart): Test level selection. When is a container not enough?

**Lab [L15](labs/L15-testing/README.md):** test the SSH role on Debian and on a RHEL-compatible system, with an idempotence check.

#### M16. CI/CD and GitOps

**Goal:** move changes to production through a controlled pipeline.

- Repository strategies: monorepo, polyrepo, separated inventory
- Pipeline stages: lint, test, build, sign, plan, approve, apply, verify
- Check mode as a "plan", and why it is not a guarantee
- GitLab CI and GitHub Actions reference pipelines
- Runner isolation, protected branches, protected environments
- Workload identity with OIDC instead of static credentials
- Promotion between environments with identical artifacts
- Concurrency locks, change windows, rollback policy
- Scheduled drift detection, and alert or repair decisions
- Version upgrades: porting guides, deprecation warnings as errors in CI

**Figures:**

- D16.1 (component): End-to-end pipeline. What exactly does the approver approve?
- D16.2 (sequence): OIDC exchange. What can an attacker do with a stolen CI variable?
- D16.3 (state): Environment promotion. Which artifact changes between staging and production?

**Lab [L16](labs/L16-cicd/README.md):** build a pipeline with a manual approval gate and a nightly drift report.

#### M17. Execution environments

**Goal:** ship the control node as an immutable image.

- The dependency problem: core, collections, Python packages, system packages
- ansible-builder and the version 3 definition file
- ansible-runner and ansible-navigator
- Minimal base images, multi-stage builds, pinned digests
- Rootless Podman, volume mounts, SSH agent, and SELinux labels
- Separate environments for legacy targets
- Rebuild cadence and vulnerability response

**Figures:**

- D17.1 (illustration): Image layers. What must never be in the image?
- D17.2 (component): Builder stages. Why is there no compiler in the final image?
- D17.3 (sequence): Navigator, runner, and container. Which process needs the SSH key?

**Lab [L17](labs/L17-execution-environments/README.md):** build a pinned execution environment, and run the pipeline of lab L16 with it.

### Part V: Security

#### M18. Threat model and controller hardening

**Goal:** treat the control node as a tier-0 asset.

- Assets: credentials, inventory, content, logs, root access to the fleet
- STRIDE analysis on the architecture from D02.1
- Attack paths: poisoned repository, malicious role, compromised target, stolen CI token
- Hostile managed node: what a target can send back through facts and results
- Arbitrary code execution by design: roles, plugins, lookups, ansible.cfg
- Control node hardening: dedicated host, restricted access, no direct Internet access
- Per-environment credentials and SSH certificates with short lifetimes
- Network segmentation and management zones
- Audit: who ran what, on which hosts, with which commit
- Detection: auditd, sudo logs, module temporary paths, SIEM correlation
- MITRE ATT&CK mapping for the abuse of automation tools

**Figures:**

- D18.1 (component): Data flow with trust boundaries. Which arrows carry data from a less trusted zone?
- D18.2 (flowchart): Attack tree. Which leaf is the cheapest in your organization?
- D18.3 (sequence): Malicious fact attempt. How can one compromised host attack the others?

**Lab [L18](labs/L18-threat-model/README.md):** audit a deliberately weak automation repository, and rank the findings.

#### M19. Secrets management

**Goal:** keep secrets out of Git, logs, process lists, and temporary files.

- Secret lifecycle: creation, distribution, use, rotation, revocation
- Ansible Vault format: AES-256-CTR, HMAC-SHA256, PBKDF2, vault IDs
- Vault limits: offline brute force, no revocation, no access audit, Git history
- File-level and variable-level encryption, readable diffs, rekeying
- Password client scripts, including TPM or hardware-token backed unlocking
- SOPS with age as an alternative for GitOps
- External managers: HashiCorp Vault, OpenBao, cloud secret stores
- Dynamic credentials and short-lived PKI certificates
- Leak channels: -v, --diff, registered variables, ps, fact cache, CI artifacts
- Secret masking in 2.22
- Automatic registration of vault content, prompted passwords, and no_log options
- register_secret and mask_secrets filters
- no_log options now keep their real value in results
- Limits: encoded or hashed copies, very short secrets, networking persistent_log_messages
- Secret scanning: gitleaks, pre-commit hooks, history cleanup

**Figures:**

- D19.1 (illustration): Vault envelope. What does an attacker need to test one password?
- D19.2 (sequence): Dynamic database credential. What is still valid if the backup of the server leaks next week?
- D19.3 (flowchart): Leak channels. Which ones does `no_log` close?
- D19.4 (state): Secret life cycle. How many minutes do you need between "leaked" and "revoked"?

**Lab [L19](labs/L19-secrets/README.md):** move a deployment from a static password to dynamic credentials, then try to make each secret leak.

#### M20. Content supply chain security

**Goal:** know the origin and integrity of everything that runs as root.

- Dependency graph: core, collections, roles, Python packages, images, binaries
- Case study: argument injection in ansible-galaxy role install (CVE-2026-11332)
- Version pinning, hashes, and lock files, including pip --require-hashes
- Collection signatures and keyring verification
- Project signing with ansible-sign, and signed Git commits
- Image signing and verification with cosign
- SBOM generation, vulnerability scanning, and VEX statements
- SLSA levels and build provenance
- Internal mirrors, quarantine, and third-party role review checklist
- Regulatory context: Cyber Resilience Act, NIS 2, IEC 62443

**Figures:**

- D20.1 (component): Trusted content chain. At which two points is a signature checked?
- D20.2 (sequence): Sign and verify. Why are the checksums signed, and not each file?
- D20.3 (object): Dependency instance graph. Which nodes does your current process verify?

**Lab [L20](labs/L20-supply-chain/README.md):** sign a project and a collection, tamper with both, and confirm that the pipeline refuses them.

#### M21. Hardening and compliance as code

**Goal:** turn a security baseline into tested, auditable code.

- Baselines: CIS Benchmarks, DISA STIG, ANSSI-BP-028
- Traceability: control identifier, role variable, task tag, test, evidence
- OpenSCAP and generated remediation: benefits and review obligations
- SSH: algorithms, authentication, access groups, configuration validation
- Kernel: sysctl, module restrictions, lockdown, boot parameters
- systemd sandboxing, scored with systemd-analyze security
- SELinux: modes, booleans, file contexts, ports, custom policy modules
- nftables, auditd, AIDE, IMA/EVM
- LUKS and TPM2 enrollment
- Audit mode first, with staged enforcement and documented exceptions
- Continuous compliance reports and drift alerts

**Figures:**

- D21.1 (class): Control traceability. Can you go from a line of the audit report to the line of code, and back?
- D21.2 (sequence): Audit, enforce, and evidence loop. Why does the audit not use the result of the enforcement tasks?
- D21.3 (state): Control status. Who owns a control in the state "Excepted"?

**Lab [L21](labs/L21-hardening/README.md):** harden a server against a selected list of controls, and produce the reports before and after.

**Pitfalls:** locking out SSH, noexec on /tmp breaking tools, enabling FIPS mode after installation, a whole benchmark applied without testing.

### Part VI: Target domains

#### M22. Linux system engineering

**Goal:** automate the risky parts of system administration.

- Unattended base installation: Kickstart, preseed, autoinstall, and the Ansible handover
- systemd units, drop-ins, timers, and tmpfiles.d
- Storage: GPT, LVM, filesystems, RAID, and safeguards against data loss
- Network configuration: NetworkManager, systemd-networkd, nmstate
- Kernel lifecycle: package pinning, parameters, DKMS modules, initramfs, GRUB
- Rolling patching: drain, snapshot, update, reboot, verify, restore
- reboot, wait_for_connection, and kernel version assertions
- Kernel regression after an update: detection, automatic fallback, version lock
- PKI, time synchronization, logs, monitoring agents, backups
- Cluster-aware maintenance: quorum, fencing, maintenance mode

**Figures:**

- D22.1 (sequence): Rolling kernel update. When does the new kernel become the default?
- D22.2 (flowchart): Update decision and fallback. Which branch works without the control node?
- D22.3 (state): Node maintenance. Which check must come before "Draining"?

**Lab [L22](labs/L22-linux-systems/README.md):** patch a three-node cluster. One node fails its health check on purpose, and must come back on the old version.

#### M23. Embedded Linux and device fleets

**Goal:** apply Ansible where its default assumptions do not hold.

- Constraints: no Python, BusyBox, Dropbear, little flash, read-only root, intermittent links
- Option matrix: raw, script, static binary modules, minimal Python, or no Ansible on the device
- Dropbear without SFTP: piped transfer
- gather_facts: false and lightweight custom fact collection
- Flash wear: remote temporary directory on tmpfs
- Image-based and configuration-based updates: what belongs in Yocto or Buildroot
- Orchestrating A/B updates with RAUC, SWUpdate, or Mender
- U-Boot environment, boot counters, watchdog, and automatic rollback
- Factory provisioning: serial numbers, device identity, TPM or secure element
- Secure boot and signing keys: why private keys never pass through a playbook
- Build infrastructure: Yocto hosts, sstate mirrors, cross toolchains
- Hardware-in-the-loop farm: labgrid, relays, serial consoles, udev rules, USB hubs
- Fleet scale: ansible-pull, VPN, message brokers, and limits of push over cellular links

**Figures:**

- D23.1 (flowchart): Device option decision. When is the right answer "no Ansible on the device"?
- D23.2 (sequence): A/B update with rollback. Who decides that the new version is bad?
- D23.3 (state): Slot states. What happens if the power fails in each state?
- D23.4 (component): Hardware-in-the-loop farm. Which parts does Ansible configure?
- D23.5 (class): Fleet model. Which attribute stops a campaign on the wrong hardware revision?

**Lab [L23](labs/L23-embedded/README.md):** update three devices that have no Python, then prove the rollback path with a bad release.

#### M24. Provisioning, cloud, and containers

**Goal:** define clear boundaries between IaC tools.

- Terraform or OpenTofu for resource lifecycle, Ansible for configuration
- Handover patterns: dynamic inventory, outputs, cloud-init, ansible-pull
- Golden images with Packer and Ansible
- Cloud and libvirt collections
- Podman: containers, pods, Quadlet units
- Kubernetes: kubernetes.core, Helm, and when GitOps controllers fit better
- Network devices: network_cli, httpapi, resource modules
- Windows targets in brief: PSRP and PowerShell

**Figures:**

- D24.1 (component): Tool responsibilities. What is passed from one tool to the next?
- D24.2 (sequence): From provisioning to configuration. Why wait for cloud-init, when SSH already answers?

**Lab [L24](labs/L24-provisioning/README.md):** describe machines with OpenTofu, then configure them through a dynamic inventory.

#### M25. Automation platforms and event-driven operation

**Goal:** choose an operating model for a team.

- What a platform adds: RBAC, credentials, scheduling, API, audit
- Options: Ansible Automation Platform, AWX, Semaphore UI, CI-only, Rundeck
- AWX status and its effect on new deployments and existing installations
- Automation mesh and Receptor
- Event-Driven Ansible: rulebooks, sources, conditions, actions
- Safe automatic remediation: rate limits, scope limits, human approval
- Observability: structured events, metrics, traces, run history
- Governance: ownership, review, naming, deprecation policy

**Figures:**

- D25.1 (flowchart): Platform components. Which connections cross your network zones?
- D25.2 (sequence): Alert to remediation. What stops a restart loop?
- D25.3 (flowchart): Platform selection. Which question matters most for your team?

**Lab [L25](labs/L25-platforms/README.md):** restart a failed service from a webhook, with a rate limit and an audit record.

#### M26. Capstone project

**Goal:** combine the course into one reviewed delivery.

- Scenario: two hardened gateways, one database, one monitoring node, three simulated devices
- Five deliverables, 20% each: inventory and collection, idempotent deployment, tests and pipeline, security, operations
- Work in pairs, one failure injected by the trainer, and a defense of 5 minutes

**Figures:**

- D26.1 (component): Target platform. Which flows must the design allow, and which must it refuse?

**Lab [L26](labs/L26-capstone/README.md):** deploy and operate a small device-management platform, and defend your decisions.

## 5. Appendices

| ID | Title | Content |
|---|---|---|
| A | [Variable precedence](book/appendices/a-precedence.md) | Full ordered list, each level tested by `examples/precedence/` |
| B | [Jinja2 filters by use case](book/appendices/b-filters.md) | By use case, each expression tested by `examples/filters/` |
| C | [Annotated ansible.cfg](book/appendices/c-ansible-cfg.md) | Annotated reference, with security and performance notes |
| D | [Command reference](book/appendices/d-commands.md) | Command line reference |
| E | [Troubleshooting](book/appendices/e-troubleshooting.md) | Symptom, cause, diagnosis, fix |
| F | [Migration guide, from ansible-core 2.16 to 2.22](book/appendices/f-migration.md) | Version by version |
| G | [Security checklist](book/appendices/g-security-checklist.md) | Controller, content, credentials, targets, pipeline |
| H | [Style guide](book/appendices/h-style-guide.md) | Naming, writing, and review checklist |
| I | [Glossary](book/appendices/i-glossary.md) | Terms and acronyms |
| J | [Assessment](book/appendices/j-assessment.md) | 60 questions, with explained answers in the handbook |

## 6. Diagrams and illustrations

| Type | Notation | Main use |
|---|---|---|
| Class | Mermaid `classDiagram` | Engine, plugin, and data models |
| Object | Mermaid `classDiagram` with `name : Type` instances | Concrete inventory, playbook, dependency graph |
| Sequence | Mermaid `sequenceDiagram` | Task execution, authentication, updates |
| State | Mermaid `stateDiagram-v2` | Task results, Molecule, update slots |
| Flowchart | Mermaid `flowchart` | Decisions, pipelines, threat models |
| Component, deployment | Mermaid `flowchart` with `subgraph` | Architecture, labs, networks |
| Illustration | Hand-written SVG | Layers, timelines, pyramids, payload formats |

- Each diagram answers one question, which is stated in its caption
- Identifiers follow `D<module>.<n>`, and never change once published
- Red marks untrusted data or a danger; the text always says it too, so that a print in gray stays readable
- Each illustration has an alternative text

## 7. Lab platform

Twelve containers, on two networks:

```mermaid
flowchart LR
  you[Your machine<br/>make lab-*] --> control[control<br/>ansible-core 2.22.1]
  subgraph mgmt[Network mgmt]
    control --> linux[web1, web2, web3, lb1<br/>Debian 12, systemd]
    control --> db1[db1<br/>Rocky Linux 9]
    control -->|raw| edge[edge1, edge2, edge3<br/>BusyBox, Dropbear, no Python]
    control -->|HTTP| bao[bao<br/>OpenBao]
    control --> bastion[bastion]
  end
  subgraph isolated[Network isolated]
    iso1[iso1]
  end
  bastion --> iso1
```

| Command | Effect |
|---|---|
| `make lab-up` | Builds the images the first time, creates the keys, starts the nodes |
| `make lab-reset LAB=05` | Clean nodes, then the preparation of this lab |
| `make lab-shell` | Copies your files to the control node, and opens a shell |
| `make lab-verify LAB=05` | Checks your work in `start/` |
| `make lab-test LAB=05` | For the trainer: the check must fail on `start/`, and pass on `solution/` |
| `make lab-clean` | Removes the containers, images, networks, and keys |

- Each lab has `README.md`, `start/`, `solution/`, and `verify.yml`
- The labs run with no Internet access once the images are built, except the image build of L17
- Keys are generated on your machine, in `labs/platform/.state/`, which Git ignores. The passwords of the labs are fixed, and valid nowhere else
- No file is mounted into the containers, so the repository can be on any file system

> The nodes run `systemd` with extra kernel capabilities. Use the platform on a workstation, never on a shared server.

**Simulated parts.** Everything runs in containers, with no virtual machine:

| Lab | Real | Simulated |
|---|---|---|
| L13 | `libubootenv`, its file format, and its commands | The flash memory is a file |
| L16 | The pipeline script | No CI server: the GitLab and GitHub files are not executed |
| L17 | Definition and build of the image | Built with Docker, by a separate script |
| L22 | Restart of `systemd`, rollback logic | Kernel and boot loader are files |
| L23 | SSH without Python, signatures, A/B slots, watchdog | No ARM64 board and no Buildroot image: the boot loader is a script |
| L24 | OpenTofu, its state, and the dynamic inventory | The machines already exist: no libvirt |

**Troubleshooting**

- "Pool overlaps with other one on this address space": choose other networks with `LAB_MGMT_SUBNET` and `LAB_ISOLATED_SUBNET`
- Nodes refuse connections: `fs.inotify.max_user_instances` may be too low. Each platform uses about 40 of the 128 default instances

## 8. Repository layout

```text
.
├── README.md                 This plan and entry point
├── Makefile                  Every command of the project
├── requirements.txt          Pinned dependencies of the converter
├── book/
│   ├── course.yml            Order of the modules, tracks
│   ├── modules/              00-introduction.md to 26-capstone.md, with the Mermaid diagrams
│   ├── appendices/           a-precedence.md to j-assessment.md
│   ├── illustrations/        Hand-written SVG
│   ├── themes/               slides.css, handbook.css, mermaid.json
│   ├── orig/                 Original course, in French
│   └── other/                Local working material, ignored by Git
├── labs/
│   ├── platform/             Dockerfiles, Compose file, lab.sh
│   └── L00-bootstrap/ ...    26 labs
├── examples/
│   ├── collection/           Reference collection acme.platform
│   ├── precedence/           One test for each precedence level
│   └── filters/              Tests of appendix B
├── tools/
│   ├── md2pdf.py             Markdown to PDF converter
│   ├── Dockerfile            Converter with all its dependencies
│   └── tests/                Unit tests of the converter
└── build/                    PDF files, ignored by Git
```

## 9. Authoring conventions

- One module is one Markdown file. `---` on its own line separates two slides
- The front matter holds `id`, `title`, `goal`, `duration`, `lab`, and `core_version`
- `<!-- talk -->` marks a slide of the 2-hour version
- `<!-- notes: ... -->` holds speaker notes: they appear in the handbook only
- A diagram is a `mermaid` block, followed by its caption: `*D02.3. One task over SSH. Question?*`
- A code block with `file=path` must be an exact excerpt of this file. A line `# ...` marks a cut
- A quote that starts with **Pitfall**, **Security**, **Version**, **Lab**, or **Remember** becomes a colored box
- Module names are always complete, for example `ansible.builtin.copy`
- A claim that depends on a version names this version

## 10. PDF converter

`tools/md2pdf.py`, Python 3.11 or later.

```mermaid
flowchart LR
  md[Markdown<br/>course.yml] --> parse[Slides, notes,<br/>excerpts]
  parse --> mm[Mermaid CLI<br/>to PNG, cached]
  parse --> html[HTML<br/>Pygments]
  mm --> html
  css[Themes] --> html
  html --> wp[WeasyPrint]
  wp --> pdf[slides, handbook, talk]
```

```console
$ .venv/bin/python tools/md2pdf.py --format slides
$ .venv/bin/python tools/md2pdf.py --format handbook --output build/handbook.pdf
$ .venv/bin/python tools/md2pdf.py --format slides --track talk
$ .venv/bin/python tools/md2pdf.py --format slides --module M10
$ .venv/bin/python tools/md2pdf.py --file README.md
$ .venv/bin/python tools/md2pdf.py --check
```

- `--check` finds missing images, broken links, duplicate identifiers, changed excerpts, figures that this README does not list, and slides that overflow
- Errors give the file and the line, with a non-zero exit code
- The text of a full slide gets smaller, in two steps, before it counts as an overflow
- No network access during a build; files outside the repository are refused
- Diagrams are cached in `build/cache`, by the SHA-256 of their source and theme
- Diagrams are PNG images at three times the screen resolution, because WeasyPrint does not draw every SVG of Mermaid correctly
- `SOURCE_DATE_EPOCH` gives reproducible files

## 11. Quality gates

| Gate | Command |
|---|---|
| Links, figures, excerpts, overflow | `make check` |
| Unit tests of the converter | `make test` |
| Unit tests of the collection | `make test-collection` |
| YAML, playbooks (`production` profile), shell scripts | `make lint` |
| Labs: `verify.yml` fails on `start/`, passes on `solution/` | `make lab-test LAB=NN` |

## 12. Original course

The course extends "Ansible: Automatisation sans agent", in `book/orig/`. Each exercise (TP) of the original has a place here:

| Original | Subject | Here |
|---|---|---|
| TP 0, 1 | Lab environment, installation | M00, M03 |
| TP 2 | Inventory and ad hoc commands | M04 |
| TP 3 | Modules | M05, M13 |
| TP 4 | First playbook | M05 |
| TP 5 | Variables | M06 |
| TP 6 | Conditions and loops | M07 |
| TP 7 | Handlers | M05 |
| TP 8 | Templates | M06 |
| TP 9 | Roles | M08 |
| TP 10 | Vault | M19 |
| TP 11 | Tags | M05 |
| TP 12 | Galaxy | M09, M20 |
| TP 13 | Error handling | M07 |
| TP 14 | Debugging | M10, appendix E |
| TP 15 | LAMP stack | Replaced by the nginx and HAProxy labs L05 and L06 |
| TP 16 | CIS hardening | M21 |
| TP 17 | Prometheus and Grafana | M14 and M25, as events and metrics; no Grafana lab |
| TP 18 | Complete infrastructure | M26 |

## 13. References

- [Ansible releases and maintenance](https://docs.ansible.com/ansible/latest/reference_appendices/release_and_maintenance.html)
- [ansible-core porting guides](https://docs.ansible.com/ansible-core/devel/porting_guides/core_porting_guides.html)
- [ansible-core 2.22 porting guide](https://docs.ansible.com/projects/ansible-core/devel/porting_guides/porting_guide_core_2.22.html)
- [Releases of the Ansible development tools](https://docs.ansible.com/projects/team-devtools/guides/releases/)
- [AWX repository](https://github.com/ansible/awx)
- [CVE-2026-11332 advisory](https://access.redhat.com/errata/RHSA-2026:42080)
