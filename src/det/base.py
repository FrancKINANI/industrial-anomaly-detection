"""Detector interface: fit on normal images only; higher score = more anomalous."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Sequence

import numpy as np


@dataclass
class ImageScore:
    path: str
    score: float
    map: np.ndarray | None = None


class Detector(Protocol):
    def fit(self, normal_fit_images: Sequence[Path]) -> None: ...
    def score(self, images: Sequence[Path]) -> list[ImageScore]: ...
    def metadata(self) -> dict: ...


def assert_fit_paths(paths: Sequence[Path]) -> None:
    """Refuse any path that is not a normal training image."""
    for path in paths:
        parts = Path(path).parts
        if "test" in parts or "ground_truth" in parts or Path(path).name.endswith("_mask.png"):
            raise ValueError(f"fit() refuses non-normal path: {path}")
