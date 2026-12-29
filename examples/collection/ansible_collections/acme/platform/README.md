# acme.platform

Reference collection of the course "Infrastructure as Code with Ansible".

| Content | Type | Built in |
|---|---|---|
| `acme.platform.ssh_server` | Role | Lab L08 |
| `acme.platform.uboot_env` | Module | Lab L13 |
| `acme.platform.siem_json` | Callback | Lab L14 |
| `acme.platform.other_slot` | Filter | Module M14 |

Run the unit tests from the control node of the lab:

```console
$ cd /course/examples/collection/ansible_collections/acme/platform
$ pytest -q tests/unit
```
