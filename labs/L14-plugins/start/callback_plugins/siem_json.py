from __future__ import annotations

DOCUMENTATION = """
name: siem_json
type: notification
short_description: Write one JSON object for each event
description: Work in progress.
options:
  path:
    description: Output file.
    type: path
    default: ansible-events.jsonl
    env: [{name: ACME_SIEM_PATH}]
"""

import json

from ansible.plugins.callback import CallbackBase


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "notification"
    CALLBACK_NAME = "siem_json"
    CALLBACK_NEEDS_ENABLED = True

    def _write(self, status, result):
        with open(self.get_option("path"), "a", encoding="utf-8") as output:
            # TODO: this line sends the whole result
            output.write(json.dumps({"status": status, "result": result.result}, default=str) + "\n")

    def v2_runner_on_ok(self, result):
        self._write("ok", result)

    def v2_runner_on_failed(self, result, ignore_errors=False):
        self._write("failed", result)
