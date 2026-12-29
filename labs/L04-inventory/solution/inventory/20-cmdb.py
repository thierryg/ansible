#!/usr/bin/env python3
"""Inventory script: turn the CMDB export into groups and host variables.

Only a fixed list of fields is imported. Copying a whole record would let anyone
who can edit the CMDB set ansible_ssh_common_args, and run commands on the control node.
"""

import json
from pathlib import Path

CMDB = Path(__file__).resolve().parents[2] / "cmdb.json"


def main() -> None:
    records = json.loads(CMDB.read_text(encoding="utf-8"))
    hostvars = {r["name"]: {"site": r["site"], "criticality": r["criticality"]} for r in records}
    print(json.dumps({
        "web": {"hosts": [r["name"] for r in records if r["role"] == "web"]},
        "db": {"hosts": [r["name"] for r in records if r["role"] == "db"]},
        # With _meta, Ansible does not call the script once for each host.
        "_meta": {"hostvars": hostvars},
    }))


if __name__ == "__main__":
    main()
