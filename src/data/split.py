"""Deterministic fit / normal-validation split of the normal training images.

Rule (ADR-0004): names sorted before sampling, sampling without replacement,
seed recorded, both lists persisted with a SHA-256 of their contents.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Iterable


def split_names(
    names: Iterable[str], seed: int, val_fraction: float = 0.2
) -> tuple[list[str], list[str]]:
    """Return ``(fit, normal_val)``, both sorted, disjoint, covering ``names``."""
    ordered = sorted(names)
    if len(set(ordered)) != len(ordered):
        raise ValueError("duplicate names in split input")
    if not 0.0 < val_fraction < 1.0:
        raise ValueError("val_fraction must be in (0, 1)")

    n_val = round(len(ordered) * val_fraction)
    if n_val == 0 or n_val == len(ordered):
        raise ValueError("split leaves an empty side; adjust val_fraction")

    normal_val = random.Random(seed).sample(ordered, n_val)
    normal_val_set = set(normal_val)
    fit = [name for name in ordered if name not in normal_val_set]
    return fit, sorted(normal_val)


def names_sha256(names: Iterable[str]) -> str:
    """Stable hash of a name list, independent of order in the input."""
    joined = "\n".join(sorted(names))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()
