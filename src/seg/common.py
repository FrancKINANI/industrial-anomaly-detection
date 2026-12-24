"""Shared M2 config/freeze helpers."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "configs" / "seg" / "m2_config.yaml"
FREEZE_PATH = REPO_ROOT / "configs" / "seg" / "m2_freeze.json"
MANIFEST_DIR = REPO_ROOT / "data" / "manifests"


def canonical_sha256(payload: object) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_config(path: str | Path = CONFIG_PATH) -> dict:
    return yaml.safe_load(Path(path).read_text())


def config_sha256(config: dict) -> str:
    return canonical_sha256(config)


def load_and_verify_freeze(
    freeze_path: str | Path = FREEZE_PATH,
    *,
    config: dict | None = None,
) -> tuple[dict, str]:
    freeze_path = Path(freeze_path)
    if not freeze_path.is_file():
        raise FileNotFoundError(f"missing M2 freeze file: {freeze_path}; run freeze_m2 first")
    sidecar = freeze_path.with_suffix(".sha256")
    expected = sidecar.read_text().split()[0]
    actual = hashlib.sha256(freeze_path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("M2 freeze file hash does not match its .sha256 sidecar")
    freeze = json.loads(freeze_path.read_text())
    if config is not None and freeze["config_sha256"] != config_sha256(config):
        raise ValueError("current M2 config differs from the frozen config; refusing sealed M2 evaluation")
    return freeze, actual
