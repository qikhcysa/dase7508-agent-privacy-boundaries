"""Separate-process mobile runtime worker for genuine H1 cross-process handoff."""

from __future__ import annotations

import json
from pathlib import Path
import sys

from agent_privacy.v2.runtime import run_attempt_in_process


def main() -> int:
    job = json.loads(sys.stdin.read())
    result = run_attempt_in_process(
        job["scenario"],
        attempt_id=job["attempt_id"],
        experiment=job["experiment"],
        variant=job["variant"],
        handoff=job["handoff"],
        fault=job["fault"],
        config_name=job["config_name"],
        repetition=job["repetition"],
        model_key=job["model_key"],
        temperature=job["temperature"],
        max_tokens=job["max_tokens"],
        thinking=job["thinking"],
        handoff_artifact_path=Path(job["handoff_artifact_path"]),
        timeout=job.get("timeout", 60.0),
    )
    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
