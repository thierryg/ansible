---
id: M20
title: Content supply chain security
goal: Know the origin and integrity of everything that runs as root.
duration: 55
lab: L20
core_version: "2.22"
---

# What you really depend on

```mermaid
classDiagram
  direction LR
  class site["infra/deploy : Repository"] {
    commit = 9f2c4e1
  }
  class ee["ee-current : Image"] {
    digest = sha256 41ab...
  }
  class core["ansible-core : PyPI package"] {
    version = 2.22.1
  }
  class jinja["jinja2 : PyPI package"] {
    version = 3.1.6
  }
  class pg["community.postgresql : Collection"] {
    version = 5.1.5
  }
  class plat["acme.platform : Collection"] {
    version = 1.0.0
  }
  class base["fedora 43 : Base image"] {
    digest = sha256 7c10...
  }
  class exporter["node_exporter : Binary"] {
    sha256 = 9e4a...
  }
  site ..> ee : runs in
  ee *-- base
  ee *-- core
  core ..> jinja
  ee *-- pg
  ee *-- plat
  site ..> exporter : downloads to the targets
```

*D20.3. Dependency instance graph. Which nodes does your current process verify?*

---

# Case study: CVE-2026-11332

`ansible-galaxy role install` reads the dependencies of a role from `meta/requirements.yml`, and passes `src` to `git clone`.

- The value was not separated from the options: a `src` that starts with a dash was an **option**
- A role author could inject git configuration, and so run code on the control node
- Severity: 7.8 (high), user interaction required, published in June 2026
- Fix: the values are passed as positional arguments

> **Remember:** the attack needs no playbook run. **Installing** a role was enough, and the malicious role could be a dependency of a dependency.

<!-- notes: The same family of flaws appeared several times in 2026. CVE-2026-105929 concerns a role name that leaves the role directory. CVE-2026-89091 concerns file entries that leave the collection, and CVE-2026-130644 concerns a collection name that is used to build the installation path before its validation. Apply the updates of ansible-core, and install content in a container without credentials. -->

---

# Pin, then verify

| Level | Example | Protects against |
|---|---|---|
| Range | `>=5.0` | Nothing |
| Version | `==5.1.5` | An unexpected update |
| Hash or commit | `--hash=sha256:...`, full SHA | A version replaced on the server |
| Signature | GPG, Sigstore | A server that lies about the hash |

```console
$ pip-compile --generate-hashes requirements.in
$ pip install --require-hashes --only-binary :all: -r requirements.txt
```

`--only-binary` matters: a source package runs `setup.py` at installation time.

---

# Chain of trust

<!-- talk -->

```mermaid
flowchart TD
  subgraph intake[Content from outside]
    direction LR
    up[Upstream<br/>Galaxy, PyPI] --> q[Quarantine] --> r{{Review of the diff,<br/>scan}}
    r -->|rejected| no([Stop])
    r -->|accepted| s[Signed by you] --> m[(Internal mirror)]
  end
  subgraph build[Your content]
    direction LR
    own[Your commits, signed] --> ci[CI build] --> a[Image, SBOM,<br/>provenance, signature]
    a --> v{{Verified before<br/>each run?}}
    v -->|no| no2([Refuse])
    v -->|yes| run[Production]
  end
  intake -->|pinned versions| build
```

*D20.1. Trusted content chain. At which two points is a signature checked?*

---

# Sign and verify

```mermaid
sequenceDiagram
  autonumber
  participant D as Developer or CI
  participant K as Signing key, HSM or KMS
  participant G as Git or registry
  participant R as Runner
  Note over D: checksum of each file
  D->>K: sign the manifest
  K-->>D: detached signature
  D->>G: push content, manifest, signature
  R->>G: fetch
  Note over R: verify the signature with the trusted keyring
  Note over R: compare each checksum
  alt all correct
    Note over R: run
  else added, removed, or changed file
    Note over R: refuse, alert
  end
```

*D20.2. Sign and verify. Why are the checksums signed, and not each file?*

---

# Collection signatures

```yaml
collections:
  - name: community.postgresql
    version: 5.1.5
    signatures:
      - https://mirror.example.com/signatures/community-postgresql-5.1.5.asc
```

```console
$ ansible-galaxy collection install -r requirements.yml \
    --keyring /etc/ansible/trusted.kbx \
    --required-valid-signature-count +1
```

- The signature covers `MANIFEST.json`, which holds the checksum of `FILES.json`, which holds one checksum for each file
- Without the `+`, a collection that has **no** signature is accepted
- Only for collections from a **server**. For a `.tar.gz` file, check `MANIFEST.json` with `gpg --verify` first: see the lab

---

# Sign a project with `ansible-sign`

```console
$ cat MANIFEST.in
include site.yml requirements.yml
recursive-include roles *
recursive-include inventories *

$ ansible-sign project gpg-sign .
$ ansible-sign project gpg-verify --keyring trusted.kbx .
[OK   ] GPG signature verification succeeded.
[OK   ] Checksum validation succeeded.
```

- Creates `.ansible-sign/sha256sum.txt` and its signature
- Also detects an **added** file: a plugin dropped in `library/` is refused
- Ansible Automation Platform checks this signature when it updates a project

---

# Sign images with cosign

```console
$ cosign sign --key hashivault://ee-signing registry.example.com/ee@sha256:41ab...
$ cosign verify --key ee.pub registry.example.com/ee@sha256:41ab...
$ cosign attest --predicate sbom.cdx.json --type cyclonedx registry.example.com/ee@sha256:41ab...
```

- Sign the **digest**, never a tag
- Podman can refuse unsigned images: `/etc/containers/policy.json`, type `sigstoreSigned`
- Keyless signing records the identity of the CI job in a public log: check that this is acceptable for your organization

---

# SBOM, scan, VEX

| Document | Answers |
|---|---|
| SBOM (SPDX, CycloneDX) | What is inside? |
| Scan report | Which known vulnerabilities match? |
| VEX | Which ones really affect us, and why not the others? |

```console
$ syft registry.example.com/ee@sha256:41ab... -o cyclonedx-json > sbom.cdx.json
$ grype sbom:sbom.cdx.json --fail-on high --vex exceptions.vex.json
```

SBOM tools find Python and system packages, but often **not** collections: add them yourself from `MANIFEST.json`.

---

# SLSA build levels

| Level | Requires |
|---|---|
| Build L1 | Provenance exists: what was built, from what, by whom |
| Build L2 | Signed provenance, from a hosted build service |
| Build L3 | Isolated build: a job cannot influence another, or forge the provenance |

A workstation can reach level 1 at most. Moving the build of your images to the CI system is the largest step, and the cheapest.

---

# Review a third-party role

1. Who maintains it? Last release, number of maintainers, open security issues
2. `meta/requirements.yml` and `meta/main.yml`: which dependencies?
3. Search for `shell`, `command`, `raw`, `get_url`, `uri`, `pipe`, `lookup('url'`
4. Python in `library/`, `*_plugins/`, `module_utils/`: read **all** of it
5. Downloads without a checksum, `validate_certs: false`
6. `become`: where, and why?
7. Copy it into your repository, or pin the commit: then review the **diff** at each update

---

# Regulatory context

| Text | Concerns | Relevant here |
|---|---|---|
| Cyber Resilience Act (EU) | Products with digital elements | SBOM, updates, vulnerability handling. Reporting since September 2026, all obligations from December 2027 |
| NIS 2 (EU) | Essential and important entities | Supply chain risk, incident reporting |
| IEC 62443-4-1 | Industrial product development | Secure development life cycle, patch management |
| IEC 62443-3-3 | Industrial systems | Access control, audit, integrity |

This is a map for engineers, not legal advice.

> **Lab L20.** Sign a project and a collection, tamper with both, and confirm that the pipeline refuses them.
