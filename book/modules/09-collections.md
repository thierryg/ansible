---
id: M09
title: Collections and content distribution
goal: Package, version, and distribute automation content.
duration: 45
lab: L09
core_version: "2.22"
---

# Anatomy of a collection

![Directory tree of a collection with the purpose of each directory](../illustrations/D09.1-collection.svg)

*D09.1. Collection structure. Which directories run on the control node?*

---

# `galaxy.yml` and `meta/runtime.yml`

```yaml file=examples/collection/ansible_collections/acme/platform/galaxy.yml
namespace: acme
name: platform
version: 1.0.0
```

```yaml file=examples/collection/ansible_collections/acme/platform/meta/runtime.yml
requires_ansible: ">=2.20.0"
action_groups:
  uboot:
    - uboot_env
```

- `requires_ansible` protects users from a version that you do not test
- `plugin_routing` renames, redirects, deprecates, or removes content without breaking playbooks
- `action_groups` lets a play set `module_defaults` for several modules at once

---

# How a name is resolved

```mermaid
flowchart TD
  n[Name in the task] --> fq{{Three parts or more?}}
  fq -->|yes| route{{Redirect in<br/>meta/runtime.yml?}}
  route -->|yes| fq
  route -->|no| found[Load from that collection]
  fq -->|no| leg{{In library/ or in<br/>the module path?}}
  leg -->|yes| shadow[Load the local file:<br/>it can shadow a builtin]
  leg -->|no| kw{{collections keyword<br/>set on the play?}}
  kw -->|yes| try[Try each collection in order]
  kw -->|no| bi[ansible.builtin, then its<br/>redirects of old short names]
```

*D09.2. Name resolution. How can a file in your repository replace `copy`?*

---

# Requirements

```yaml
collections:
  - name: community.general
    version: "==14.1.0"
  - name: acme.platform
    source: https://galaxy.example.com/api/galaxy/content/published/
    version: ">=1.0.0,<2.0.0"
  - name: https://git.example.com/infra/acme.network.git
    type: git
    version: 4f2c1d9e8b7a6f5e4d3c2b1a09f8e7d6c5b4a392   # a commit, not a branch
roles:
  - name: geerlingguy.docker
    version: 7.4.1
```

- A range in a library, an exact version in a deployment
- `ansible-galaxy install -r requirements.yml` installs both sections

---

# Semantic versioning for automation

| Change | Version |
|---|---|
| New role, new optional variable | Minor |
| New **required** variable | Major |
| Default value that changes the result on a host | Major |
| Module option removed | Major, after a deprecation period |
| Bug fix, same interface | Patch |
| Drop a supported operating system or `ansible-core` | Major |

> **Remember:** the interface of a role is what it **does to a host**, not only its variables. A new default that restarts a service is a breaking change.

---

# Build, install, verify

```console
$ ansible-galaxy collection build --output-path dist/
$ ansible-galaxy collection install dist/acme-platform-1.0.0.tar.gz -p ./collections
$ ansible-galaxy collection list acme.platform
$ ansible-galaxy collection verify acme.platform --offline
```

- `MANIFEST.json` and `FILES.json` hold a SHA-256 checksum of each file
- `verify` compares the installed files with these checksums, or with the server
- Checksums detect an accident. A **signature** detects an attacker: see module M20

---

# Private distribution

| Solution | Strength | Limit |
|---|---|---|
| Git tags | Nothing to install | No search, no signature check |
| Galaxy NG, Automation Hub | Approval workflow, signatures | A service to operate |
| Artifactory, Nexus, Pulp | One repository for all formats | Depends on the edition |
| Directory of tarballs | Works offline | Manual |

```ini
[galaxy]
server_list = internal
[galaxy_server.internal]
url = https://galaxy.example.com/api/galaxy/
```

Pass the token with `ANSIBLE_GALAXY_SERVER_INTERNAL_TOKEN`, not in the file.

---

# Promotion to an air-gapped site

```mermaid
sequenceDiagram
  autonumber
  participant D as Connected builder
  participant Q as Quarantine and review
  participant M as Transfer medium
  participant A as Air-gapped control node
  Note over D: ansible-galaxy collection download -r requirements.yml
  D->>Q: tarballs and requirements.yml
  Note over Q: scan, review the diff, sign
  Q->>M: tarballs, signatures, checksums
  M->>A: import
  Note over A: verify the signatures
  Note over A: ansible-galaxy collection install -r requirements.yml --offline
```

*D09.3. Air-gapped promotion. At which step does the content become trusted?*

<!-- notes: The download command also writes a requirements.yml file that points to the local tarballs, including the dependencies. The review step must compare the new version with the previous one: a full review of each version is not realistic. -->

---

# Documentation and changelog

- `ansible-doc` reads the documentation from the code: no second source
- `antsibull-docs` builds a website from it
- `antsibull-changelog` builds `CHANGELOG.rst` from one fragment for each merge request

```yaml
# changelogs/fragments/42-uboot-diff.yml
minor_changes:
  - uboot_env - add diff mode support (https://git.example.com/infra/platform/-/merge_requests/42).
```

> **Lab L09.** Move the role of module M08 into a collection, and install it with no network access.
