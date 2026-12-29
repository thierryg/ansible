#!/usr/bin/python
# Copyright: Thierry Gayet
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import annotations

DOCUMENTATION = r"""
module: uboot_env
short_description: Manage U-Boot environment variables from Linux
version_added: "1.0.0"
description:
  - Reads and writes the U-Boot environment with C(fw_printenv) and C(fw_setenv).
  - All the changes of one task are written in one operation.
options:
  vars:
    description:
      - Variables to manage, as a dictionary of names and values.
      - With O(state=absent), only the names are used.
    type: dict
    required: true
  state:
    description: Whether the variables must have these values, or must not exist.
    type: str
    choices: [present, absent]
    default: present
  config:
    description: Path of an alternative C(fw_env.config) file.
    type: path
requirements:
  - fw_printenv and fw_setenv on the managed node, from libubootenv
author:
  - Thierry Gayet (@acme)
"""

EXAMPLES = r"""
- name: Mark the running slot as good
  acme.platform.uboot_env:
    vars:
      upgrade_available: 0
      bootcount: 0

- name: Remove a variable of the factory test
  acme.platform.uboot_env:
    vars: {factory_mode: ""}
    state: absent
"""

RETURN = r"""
names:
  description: Names of the variables that were changed, or would be changed in check mode.
  returned: success
  type: list
  elements: str
  sample: [bootcount]
"""

from ansible.module_utils.basic import AnsibleModule  # noqa: E402


def parse(text: str) -> dict[str, str]:
    """Turn the output of fw_printenv into a dictionary."""
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def as_text(value: object) -> str:
    """U-Boot stores strings only. YAML booleans become 1 and 0."""
    if isinstance(value, bool):
        return "1" if value else "0"
    return "" if value is None else str(value)


def plan(current: dict[str, str], wanted: dict[str, str], state: str) -> dict[str, str | None]:
    """Return the variables to write. None means: delete the variable."""
    if state == "absent":
        return {name: None for name in wanted if name in current}
    return {name: value for name, value in wanted.items() if current.get(name) != value}


def invalid_names(names) -> list[str]:
    """fw_setenv reads one variable for each line: a crafted name or value could add another one."""
    return [n for n in names if not n or any(c in n for c in "= \t\r\n")]


def render(environment: dict[str, str], names) -> str:
    return "".join(f"{name}={environment[name]}\n" for name in sorted(names) if name in environment)


class UbootEnv:
    def __init__(self, module: AnsibleModule, config: str | None) -> None:
        self.module, self.config = module, config

    def run(self, name: str, *arguments: str, data: str | None = None) -> str:
        argv = [self.module.get_bin_path(name, required=True)]
        if self.config:
            argv += ["-c", self.config]
        rc, out, err = self.module.run_command([*argv, *arguments], data=data)
        if rc != 0:
            self.module.fail_json(msg=f"{name} failed: {err.strip()}", rc=rc, stdout=out, stderr=err)
        return out

    def read(self) -> dict[str, str]:
        return parse(self.run("fw_printenv"))

    def write(self, changes: dict[str, str | None]) -> None:
        # libubootenv script format: "name=value" sets, "name=" deletes.
        script = "".join(f"{name}={value or ''}\n" for name, value in sorted(changes.items()))
        self.run("fw_setenv", "-s", "-", data=script)


def main() -> None:
    module = AnsibleModule(
        argument_spec={
            "vars": {"type": "dict", "required": True},
            "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
            "config": {"type": "path"},
        },
        supports_check_mode=True,
    )
    wanted = {name: as_text(value) for name, value in module.params["vars"].items()}
    state = module.params["state"]
    if bad := invalid_names(wanted):
        module.fail_json(msg=f"invalid variable names: {bad}")
    if state == "present":
        if multiline := [name for name, value in wanted.items() if "\n" in value]:
            module.fail_json(msg=f"values must be on one line: {multiline}")
        if empty := [name for name, value in wanted.items() if value == ""]:
            module.fail_json(msg=f"U-Boot cannot store an empty value, use state=absent: {empty}")

    environment = UbootEnv(module, module.params["config"])
    current = environment.read()
    changes = plan(current, wanted, state)
    after = {k: v for k, v in {**current, **changes}.items() if v is not None}
    diff = {
        "before_header": "U-Boot environment", "after_header": "U-Boot environment",
        "before": render(current, wanted), "after": render(after, wanted),
    }
    if changes and not module.check_mode:
        environment.write(changes)
    module.exit_json(changed=bool(changes), diff=diff, names=sorted(changes))


if __name__ == "__main__":
    main()
