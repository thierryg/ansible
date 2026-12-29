---
id: G
title: Security checklist
---

# Controller

- [ ] Dedicated host or runner, with no other service and no interactive user
- [ ] Updates of ansible-core within a fixed delay, and a watch on its advisories
- [ ] Access with a second factor, session recording
- [ ] No private key without a passphrase or hardware protection; short-lived SSH certificates preferred
- [ ] `host_key_checking = True` everywhere
- [ ] Logs sent to another system, that the administrators of the controller cannot change
- [ ] Encrypted disk, and backups encrypted with another key
- [ ] Outgoing network limited to the targets, the Git server, and the registry

---

# Content

- [ ] Protected branch, review by an owner of the target system
- [ ] Exact versions and hashes for Python, collections, roles, and images
- [ ] Internal mirror; no installation from the Internet during a run
- [ ] Signatures verified **before** the run, with a keyring that the author of the content cannot change
- [ ] Third-party roles read in full, then their diffs
- [ ] No `curl | sh`, no `validate_certs: false`

---

# Credentials

- [ ] No secret in clear text in Git: `gitleaks` before the commit, and in CI
- [ ] One vault ID or path for each environment
- [ ] Dynamic credentials for databases and clouds
- [ ] Known answer to "who uses this secret, and how do we revoke it?"
- [ ] `no_log` on tasks that return a secret, `register_secret` on values that come from outside
- [ ] Rotation tested, and not only written

---

# Targets

- [ ] Named automation account, that can be told from people in the logs
- [ ] `sudo` limited where possible, and always logged
- [ ] Automation account in `AllowGroups`, connections accepted from the bastion only
- [ ] Remote temporary directory not shared: no `allow_world_readable_tmpfiles`
- [ ] Hardening audited each night, by code that is independent of the enforcement

---

# Pipeline

- [ ] Code from a merge request never runs with production credentials
- [ ] Runners for production are separate from the runners for tests
- [ ] Manual approval by another person for production
- [ ] One deployment at a time for each environment
- [ ] Identity of the job by OIDC, in place of stored tokens
- [ ] Output and artifacts checked for secrets, with a short retention
- [ ] SBOM, provenance, and signature for each execution environment
- [ ] Nightly drift report that somebody reads
- [ ] Tested procedure to stop all automation at once
