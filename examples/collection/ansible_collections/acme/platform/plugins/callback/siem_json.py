# Copyright: Thierry Gayet
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import annotations

DOCUMENTATION = """
name: siem_json
type: notification
short_description: Write one JSON object for each event
version_added: "1.0.0"
description:
  - Appends events to a file that a log collector forwards to a SIEM.
  - Reports identifiers and states, never the whole result of a task.
  - Every line goes through the secret masking of ansible-core 2.22.
options:
  path:
    description: File that receives one JSON object for each line.
    type: path
    default: ansible-events.jsonl
    env: [{name: ACME_SIEM_PATH}]
    ini: [{section: callback_siem_json, key: path}]
"""

import getpass
import json
import os
import socket
import uuid
from datetime import datetime, timezone

from ansible.plugins.callback import CallbackBase

try:
    from ansible.module_utils.secrets import mask_secrets
except ImportError:  # ansible-core < 2.22 has no masking API

    def mask_secrets(value: str) -> str:
        return value


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "notification"
    CALLBACK_NAME = "acme.platform.siem_json"
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self) -> None:
        super().__init__()
        self.run_id = str(uuid.uuid4())
        self.path = ""

    def set_options(self, task_keys=None, var_options=None, direct=None) -> None:
        super().set_options(task_keys=task_keys, var_options=var_options, direct=direct)
        self.path = self.get_option("path")
        # Create the file with a strict mode before the first event.
        os.close(os.open(self.path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600))

    def _emit(self, event: str, **fields: object) -> None:
        record = {
            "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "run_id": self.run_id,
            "event": event,
            **fields,
        }
        line = mask_secrets(json.dumps(record, default=str, sort_keys=True))
        with open(self.path, "a", encoding="utf-8") as output:
            output.write(line + "\n")

    def _task(self, status: str, result) -> None:
        data = result.result
        self._emit(
            "task", status=status, host=result.host.get_name(), task=result.task_name,
            action=result.task.action, changed=bool(data.get("changed", False)),
            message=str(data.get("msg", ""))[:500] if status in ("failed", "unreachable") else None,
        )

    def v2_playbook_on_start(self, playbook) -> None:
        self._emit("start", playbook=playbook._file_name, user=getpass.getuser(),
                   controller=socket.gethostname(), commit=os.environ.get("CI_COMMIT_SHA"))

    def v2_runner_on_ok(self, result) -> None:
        self._task("ok", result)

    def v2_runner_on_failed(self, result, ignore_errors=False) -> None:
        self._task("ignored" if ignore_errors else "failed", result)

    def v2_runner_on_unreachable(self, result) -> None:
        self._task("unreachable", result)

    def v2_playbook_on_stats(self, stats) -> None:
        self._emit("end", hosts={host: stats.summarize(host) for host in sorted(stats.processed)})
