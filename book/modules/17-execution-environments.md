---
id: M17
title: Execution environments
goal: Ship the control node as an immutable image.
duration: 45
lab: L17
core_version: "2.22"
---

# The dependency problem

One playbook depends on four kinds of software:

| Kind | Example | Declared in |
|---|---|---|
| Engine | `ansible-core` 2.22.1 | `execution-environment.yml` |
| Collections | `community.postgresql` 5.1.5 | `requirements.yml` |
| Python packages | `psycopg`, `boto3` | `requirements.txt` |
| System packages | `openssh-clients`, `git` | `bindep.txt` |

"It works on my machine" becomes "it works in this image", with one digest to compare.

---

# Definition file, version 3

```yaml file=labs/L17-execution-environments/solution/execution-environment.yml
version: 3
images:
  base_image:
    name: docker.io/library/fedora:43
dependencies:
  ansible_core:
    package_pip: ansible-core==2.22.1
  ansible_runner:
    package_pip: ansible-runner==2.4.3
  galaxy: requirements.yml
  python: requirements.txt
```

- In production, replace the tag of the base image by a digest: `name@sha256:...`
- `additional_build_steps` adds instructions before or after each stage
- `ansible-builder introspect` shows the dependencies that the collections declare

---

# Build stages

```mermaid
flowchart TD
  subgraph ctx[Prepare]
    direction LR
    def[execution-<br/>environment.yml] --> create[ansible-builder create] --> dir[context/<br/>Containerfile and files]
  end
  subgraph img[Build the image, four stages]
    direction LR
    base[base<br/>Python, ansible-core] --> galaxy[galaxy<br/>collections] --> builder[builder<br/>compile wheels] --> final[final<br/>wheels and collections,<br/>no compiler]
  end
  push[Scan, sign, push by digest]
  ctx --> img --> push
```

*D17.2. Builder stages. Why is there no compiler in the final image?*

---

# Image layers

![Stack of image layers: base image, Python and ansible-core, system packages, collections, with the project mounted at run time](../illustrations/D17.1-layers.svg)

*D17.1. Image layers. What must never be in the image?*

<!-- notes: Secrets, inventories, and playbooks. The image holds tools, and the project is mounted at run time. A secret in a layer stays there even if a later layer deletes the file: anyone who can pull the image can read it. -->

---

# From navigator to the target

```mermaid
sequenceDiagram
  autonumber
  participant N as ansible-navigator
  participant P as Podman
  participant R as ansible-runner, in the container
  participant A as ansible-playbook
  participant T as Managed node
  N->>P: run image, mount project, SSH agent
  P->>R: start
  R->>A: start with a callback for events
  A->>T: SSH
  T-->>A: results
  A-->>R: events
  R-->>N: JSON events and artifact file
  Note over N: replay, inspect each task
```

*D17.3. Navigator, runner, and container. Which process needs the SSH key?*

---

# Mounts, agent, SELinux

```console
$ ansible-navigator run site.yml \
    --execution-environment-image registry.example.com/ee@sha256:... \
    --pull-policy missing --mode stdout
```

- Without navigator: `podman run --rm -v "$PWD:/runner/project:Z" ...`
- `:Z` sets a private SELinux label: without it, the container cannot read the project
- Mount the **socket** of the agent, never the private key
- Rootless Podman: root in the container is your user outside

---

# One environment for each constraint

| Environment | `ansible-core` | Targets |
|---|---|---|
| `ee-current` | 2.22 | Python 3.9 and later |
| `ee-network` | 2.22, with network collections | Switches, firewalls |
| `ee-legacy` | 2.16, isolated | RHEL 7 and 8, until they are replaced |

> **Security:** `ansible-core` 2.16 gets no upstream security fix any more. Run the legacy environment on a separate runner, for these hosts only, and give it an end date.

---

# Rebuild cadence

- Rebuild each week, even without a change: the base image gets security fixes
- Scan the image at build time, and scan the **deployed** digests each day: new vulnerabilities appear in old images
- Keep the previous digests: rollback is a one-line change
- Record the digest in the log of each run

> **Lab L17.** Build a pinned execution environment, and run the pipeline of lab L16 with it.
