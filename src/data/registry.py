"""Dataset registry: resolves dataset ids to roots and enforces declared access."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

ACCESS_VALUES = {"sealed_test", "module_eval", "train_only"}


class RegistryError(ValueError):
    """The registry is missing a mandatory field or references an unknown value."""


def load_registry(
    path: str | Path, data_root: str | os.PathLike | None = None
) -> dict[str, dict]:
    """Load ``data/registry.yaml`` and expand ``${DATA_ROOT}`` in every root."""
    path = Path(path)
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict) or "datasets" not in raw:
        raise RegistryError(f"{path}: missing top-level 'datasets' mapping")

    datasets: dict[str, dict] = {}
    for dataset_id, entry in raw["datasets"].items():
        license_name = entry.get("license")
        if not license_name or license_name == "TBD":
            raise RegistryError(f"{dataset_id}: a verified licence is required")
        access = entry.get("access")
        if access not in ACCESS_VALUES:
            raise RegistryError(f"{dataset_id}: access must be one of {sorted(ACCESS_VALUES)}")
        if not entry.get("modules"):
            raise RegistryError(f"{dataset_id}: at least one module must be declared")

        root = _expand_root(entry["root"], data_root)
        datasets[dataset_id] = {**entry, "root": str(root)}
    return datasets


def get_dataset(
    path: str | Path, dataset_id: str, data_root: str | os.PathLike | None = None
) -> dict:
    datasets = load_registry(path, data_root)
    if dataset_id not in datasets:
        raise RegistryError(f"unknown dataset_id {dataset_id!r}; known: {sorted(datasets)}")
    return datasets[dataset_id]


def _expand_root(root: str, data_root: str | os.PathLike | None) -> Path:
    if "${DATA_ROOT}" in root:
        if data_root is None:
            raise RegistryError("root uses ${DATA_ROOT} but DATA_ROOT is not set")
        root = root.replace("${DATA_ROOT}", str(data_root))
    if "${" in root:
        raise RegistryError(f"unresolved variable in root: {root}")

    resolved = Path(root).expanduser()
    if not resolved.is_absolute():
        resolved = Path(__file__).resolve().parents[2] / resolved
    return resolved
