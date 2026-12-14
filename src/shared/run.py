"""Minimal run record writer: one immutable directory per run."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, timeout=5, check=False
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _threads() -> dict:
    names = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
    return {name: os.environ.get(name, "unset") for name in names}


def config_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]


def make_run_id(module: str, payload: dict, date: str | None = None) -> str:
    date = date or datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"{module}-{date}-{config_hash(payload)}"


class RunRecord:
    """Create ``outputs/runs/<module>/<run_id>/``; refuse to overwrite a run."""

    def __init__(self, runs_root: str | Path, module: str, run_id: str, config: dict, run_class: str):
        self.run_id = run_id
        self.run_class = run_class
        self.path = Path(runs_root) / module / run_id
        if self.path.exists():
            raise FileExistsError(f"run already exists: {self.path}")
        self.path.mkdir(parents=True)
        self.config = config
        self._write_yaml("config.yaml", config)
        self._log_lines: list[str] = []

    def write_metadata(self, metadata: dict) -> None:
        payload = {
            "run_id": self.run_id,
            "run_class": self.run_class,
            "created_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "command": " ".join(sys.argv),
            "git_commit": _git("rev-parse", "HEAD"),
            "git_dirty": bool(_git("status", "--porcelain")),
            "threads": _threads(),
            "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            **metadata,
        }
        self._write_json("metadata.json", payload)

    def write_metrics(self, metrics: dict) -> None:
        self._write_json("metrics.json", metrics)

    def write_per_item(self, rows: list[dict]) -> None:
        if not rows:
            return
        columns = list(dict.fromkeys(key for row in rows for key in row))
        lines = [",".join(columns)]
        for row in rows:
            lines.append(",".join(str(row.get(column, "")) for column in columns))
        (self.path / "per_item.csv").write_text("\n".join(lines) + "\n")

    def write_summary(self, text: str) -> None:
        (self.path / "summary.md").write_text(text)

    def log(self, message: str) -> None:
        self._log_lines.append(message)
        (self.path / "log.txt").write_text("\n".join(self._log_lines) + "\n")

    def _write_yaml(self, name: str, payload: dict) -> None:
        (self.path / name).write_text(yaml.safe_dump(payload, sort_keys=False))

    def _write_json(self, name: str, payload: dict) -> None:
        (self.path / name).write_text(json.dumps(payload, indent=2, default=str) + "\n")
