from __future__ import annotations

import json

import pytest
from ansible.module_utils.testing import patch_module_args
from ansible_collections.acme.platform.plugins.modules import uboot_env


def test_parse_keeps_equal_signs_in_the_value():
    assert uboot_env.parse("bootargs=root=/dev/mmcblk0p2 ro\n") == {"bootargs": "root=/dev/mmcblk0p2 ro"}


@pytest.mark.parametrize(
    ("current", "wanted", "state", "expected"),
    [
        ({"a": "1"}, {"a": "1"}, "present", {}),
        ({"a": "1"}, {"a": "2"}, "present", {"a": "2"}),
        ({}, {"a": "1"}, "present", {"a": "1"}),
        ({"a": "1"}, {"a": ""}, "absent", {"a": None}),
        ({}, {"a": ""}, "absent", {}),
    ],
)
def test_plan(current, wanted, state, expected):
    assert uboot_env.plan(current, wanted, state) == expected


def test_booleans_become_digits():
    assert [uboot_env.as_text(v) for v in (True, False, 3, None)] == ["1", "0", "3", ""]


def run(monkeypatch, capsys, arguments: dict, current: str) -> tuple[dict, list]:
    """Run main() with a fake environment. Return the result and the scripts written."""
    written = []

    def fake_run(self, name, *arguments, data=None):
        if name == "fw_setenv":
            written.append(data)
        return current

    monkeypatch.setattr(uboot_env.UbootEnv, "run", fake_run)
    with patch_module_args(arguments), pytest.raises(SystemExit):
        uboot_env.main()
    return json.loads(capsys.readouterr().out), written


def test_second_run_changes_nothing(monkeypatch, capsys):
    result, written = run(monkeypatch, capsys, {"vars": {"bootcount": 0}}, "bootcount=0\n")
    assert result["changed"] is False
    assert written == []


def test_check_mode_predicts_and_writes_nothing(monkeypatch, capsys):
    arguments = {"vars": {"bootcount": 0}, "_ansible_check_mode": True}
    result, written = run(monkeypatch, capsys, arguments, "bootcount=3\n")
    assert result["changed"] is True
    assert result["diff"]["before"] == "bootcount=3\n"
    assert result["diff"]["after"] == "bootcount=0\n"
    assert written == []


def test_all_changes_are_written_at_once(monkeypatch, capsys):
    _, written = run(monkeypatch, capsys, {"vars": {"b": 2, "a": 1}}, "")
    assert written == ["a=1\nb=2\n"]


@pytest.mark.parametrize("variables", [{"a=b": "1"}, {"a\nb": "1"}, {"a": "1\nb=2"}, {"a": ""}])
def test_injection_and_empty_values_are_refused(monkeypatch, capsys, variables):
    result, written = run(monkeypatch, capsys, {"vars": variables}, "")
    assert result["failed"] is True
    assert written == []
