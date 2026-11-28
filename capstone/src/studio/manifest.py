"""Per-record step checkpoints, so a killed run resumes without redoing finished work."""

import json
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any


class Manifest:
    def __init__(self, path: Path | str, record_id: str):
        self.path = Path(path)
        self.record_id = record_id
        self.steps: dict[str, dict[str, Any]] = {}
        self.skipped: list[str] = []
        self.ran: list[str] = []
        if self.path.exists():
            data = json.loads(self.path.read_text())
            if data.get("record_id") != record_id:
                raise ValueError(
                    f"{self.path} belongs to record {data.get('record_id')!r}, "
                    f"not {record_id!r}"
                )
            self.steps = data.get("steps", {})

    def is_done(self, step: str) -> bool:
        return self.steps.get(step, {}).get("status") == "done"

    def outputs(self, step: str) -> dict[str, Any]:
        return self.steps[step]["outputs"]

    def save(self) -> None:
        """Atomic write: a crash mid-save never leaves a half-written manifest."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"record_id": self.record_id, "steps": self.steps}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            json.dump(payload, f, indent=2, sort_keys=True)
        os.replace(tmp, self.path)

    def run_step(
        self, step: str, fn: Callable[[], dict[str, Any]]
    ) -> tuple[dict[str, Any], bool]:
        """Run `fn` unless the step is already done. Returns (outputs, was_skipped).

        `fn` must return JSON-serializable outputs, typically object storage keys.
        The checkpoint is written only after `fn` succeeds.
        """
        if self.is_done(step):
            self.skipped.append(step)
            return self.outputs(step), True
        started = time.time()
        outputs = fn()
        self.steps[step] = {
            "status": "done",
            "outputs": outputs,
            "seconds": round(time.time() - started, 3),
        }
        self.ran.append(step)
        self.save()
        return outputs, False

    def resume_report(self) -> dict[str, list[str]]:
        """Evidence for the capstone: which steps were skipped and which were run."""
        return {"skipped": list(self.skipped), "ran": list(self.ran)}
