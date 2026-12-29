---
id: I
title: Glossary
---

# Ansible terms

| Term | Meaning |
|---|---|
| Action plugin | Part of a task that runs on the control node, often before a module |
| Ad hoc command | One task, without a playbook |
| AnsiballZ | Format of the Python payload: a ZIP archive inside a script |
| Become | Change of user on the target, for example with `sudo` |
| Callback | Plugin that receives the events of a run |
| Check mode | Prediction, without a change |
| Collection | Unit of distribution: roles, modules, and plugins, with a version |
| Control node, managed node | Where Ansible runs, and what it manages |
| Execution environment | Container image with ansible-core, its dependencies, and collections |
| Fact | Data that Ansible reads on a host |
| FQCN | Fully qualified collection name: `namespace.collection.name` |
| Handler | Task that runs at a flush point, if it was notified |
| Lookup | Plugin that reads data on the control node |
| Module | Program that runs on the target, and returns JSON |
| Strategy | Order in which the hosts go through the tasks |
| Vault ID | Label that selects the password of an encrypted file |

---

# Systems and embedded

| Term | Meaning |
|---|---|
| A/B update | Two system slots: write the inactive one, then switch |
| BusyBox | Many Unix tools in one small binary |
| DKMS | Builds kernel modules again for each new kernel |
| dm-verity | Checks each block of a read-only file system |
| Dropbear | Small SSH server for embedded systems |
| Fencing | Isolating a failed node, often by a power cut |
| HIL | Hardware in the loop: tests on real boards |
| HSM, TPM, secure element | Hardware that keeps keys, and never gives them out |
| IMA/EVM | Kernel functions that measure and check files |
| initramfs | Small system that prepares the start of the real one |

---

# Systems and embedded, continued

| Term | Meaning |
|---|---|
| labgrid | Tool that controls and shares boards for tests |
| Quorum | Minimum number of nodes that must agree |
| RAUC, SWUpdate, Mender | Update systems for embedded Linux |
| Watchdog | Timer that resets the machine if the software stops answering |

---

# Security and delivery

| Term | Meaning |
|---|---|
| CRA | Cyber Resilience Act of the European Union |
| Drift | Difference between the declared and the real state |
| GitOps | Git holds the wanted state, and an automatic process applies it |
| mTLS | TLS where both sides show a certificate |
| NIS 2 | European directive on the security of networks and information systems |
| OIDC | OpenID Connect: here, the identity of a CI job |
| Provenance | Signed statement: what was built, from what, and by whom |
| RBAC | Rights given to roles, and roles given to people |
| SBOM | Software bill of materials: list of components |
| SCAP, OpenSCAP | Standard and tool for compliance checks |
| Sigstore, cosign | Signature of artifacts |
| SLSA | Levels of protection for a build process |
| SOPS, age | Encryption of values in files, and the tool for its keys |
| STRIDE | Six types of threat, used to analyze a design |
| VEX | Statement: does this vulnerability affect this product? |
