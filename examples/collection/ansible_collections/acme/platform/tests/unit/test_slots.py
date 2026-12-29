from __future__ import annotations

import pytest
from ansible.errors import AnsibleFilterError
from ansible_collections.acme.platform.plugins.filter.slots import other_slot


def test_other_slot():
    assert [other_slot("a"), other_slot("b")] == ["b", "a"]


@pytest.mark.parametrize("value", ["c", "", None, 1, ["a"]])
def test_other_slot_refuses_anything_else(value):
    with pytest.raises(AnsibleFilterError, match="expects 'a' or 'b'"):
        other_slot(value)
