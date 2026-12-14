"""Normal-image access used by fitting code; rejects any test or mask path."""

from __future__ import annotations

from pathlib import Path, PurePosixPath


class LeakageError(RuntimeError):
    """A path outside the normal fitting/validation partitions was requested."""


def normal_image_paths(root: str | Path, relative_paths: list[str]) -> list[Path]:
    """Resolve ``train/good`` images only; refuse test images, masks, escapes."""
    root = Path(root)
    resolved: list[Path] = []
    for relative in relative_paths:
        if Path(relative).is_absolute():
            raise LeakageError(f"absolute path refused: {relative}")
        parts = PurePosixPath(relative).parts
        if ".." in parts or (parts[:2] != ("train", "good")):
            raise LeakageError(f"only train/good images may be read here: {relative}")
        if relative.lower().endswith("_mask.png"):
            raise LeakageError(f"mask refused: {relative}")
        path = root.joinpath(*parts)
        if not path.is_file():
            raise FileNotFoundError(path)
        resolved.append(path)
    return resolved
