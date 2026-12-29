#!/usr/bin/env python3
"""Inventory script: turn the output "machines" of OpenTofu into groups."""

import json
import os
import subprocess

PROJECT = os.environ.get("LAB24_PROJECT", "/tmp/lab24")


def read_outputs() -> dict:
    command = ["tofu", f"-chdir={PROJECT}", "output", "-json", "machines"]
    return json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)


def main() -> None:
    inventory: dict = {"_meta": {"hostvars": {}}}
    for name, machine in sorted(read_outputs().items()):
        inventory.setdefault(machine["role"], {"hosts": []})["hosts"].append(name)
        inventory["_meta"]["hostvars"][name] = {"ansible_host": machine["address"]}
    print(json.dumps(inventory))


if __name__ == "__main__":
    main()
