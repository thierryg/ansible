#!/usr/bin/python
from __future__ import annotations

from ansible.module_utils.basic import AnsibleModule


def plan(current: dict, wanted: dict, state: str) -> dict:
    """Return the variables to write. None means: delete the variable."""
    raise NotImplementedError("TODO")


def main() -> None:
    module = AnsibleModule(
        argument_spec={
            "vars": {"type": "dict", "required": True},
            "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
        },
        supports_check_mode=False,  # TODO
    )
    module.fail_json(msg="TODO")


if __name__ == "__main__":
    main()
