# Copyright: Thierry Gayet
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import annotations

from ansible.errors import AnsibleFilterError


def other_slot(slot: str) -> str:
    """Return the inactive slot of an A/B device."""
    slots = {"a": "b", "b": "a"}
    try:
        return slots[slot]
    except (KeyError, TypeError):
        raise AnsibleFilterError(f"other_slot expects 'a' or 'b', got {slot!r}") from None


class FilterModule:
    def filters(self) -> dict:
        return {"other_slot": other_slot}
