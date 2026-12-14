"""Build and verify the SHA-256 manifest of a dataset directory.

At access level L0 the manifest records folder counts, image headers and file
hashes only: mask pixels are never decoded here.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from .split import names_sha256, split_names

OFFICIAL_BOTTLE = {
    "train_good": 209,
    "test_good": 20,
    "defect_dirs": {"broken_large": 20, "broken_small": 22, "contamination": 21},
}


class DatasetError(ValueError):
    """The directory does not match the declared dataset layout."""


class ManifestError(DatasetError):
    """A manifest no longer matches the files on disk."""


@dataclass(frozen=True)
class Layout:
    root: Path
    train_good: list[Path]
    test_good: list[Path]
    defects: dict[str, list[Path]]
    masks: dict[str, list[Path]]

    @property
    def all_paths(self) -> list[Path]:
        groups = [self.train_good, self.test_good, *self.defects.values(), *self.masks.values()]
        return [path for group in groups for path in group]

    @property
    def counts(self) -> dict[str, int]:
        return {
            "train_good": len(self.train_good),
            "test_good": len(self.test_good),
            "test_defect": sum(len(paths) for paths in self.defects.values()),
        }


def scan_dataset(root: str | Path, expected: dict | None = None) -> Layout:
    """Discover the MVTec layout and validate it before any model is fitted."""
    root = Path(root)
    train_dir = root / "train" / "good"
    test_dir = root / "test"
    if not train_dir.is_dir() or not test_dir.is_dir():
        raise DatasetError(f"{root}: expected train/good and test/ directories")

    defect_names = sorted(p.name for p in test_dir.iterdir() if p.is_dir() and p.name != "good")
    if not defect_names:
        raise DatasetError(f"{root}: no defect directory under test/")

    layout = Layout(
        root=root,
        train_good=_png_files(train_dir),
        test_good=_png_files(test_dir / "good"),
        defects={name: _png_files(test_dir / name) for name in defect_names},
        masks={name: _png_files(root / "ground_truth" / name) for name in defect_names},
    )
    _check_pairing(layout)
    _check_sizes(layout)
    if expected is not None:
        _check_counts(layout, expected)
    return layout


def build_manifest(
    root: str | Path,
    *,
    dataset_id: str,
    version: str,
    license: str,
    seed: int,
    expected: dict | None = None,
) -> dict:
    """Return the manifest described in ``docs/DATA_PROTOCOL.md`` §3."""
    if not dataset_id or not version or not license:
        raise DatasetError("dataset_id, version and licence are mandatory")
    layout = scan_dataset(root, expected)

    fit, normal_val = split_names([p.name for p in layout.train_good], seed)
    files = [
        {
            "path": path.relative_to(layout.root).as_posix(),
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
        }
        for path in sorted(layout.all_paths)
    ]
    return {
        "dataset_id": dataset_id,
        "version": version,
        "source": "mvtec_ad",
        "license": license,
        "created_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "builder": "src.data.manifest",
        "seed": seed,
        "counts": layout.counts,
        "splits": {
            "fit": {"count": len(fit), "sha256": names_sha256(fit)},
            "normal_val": {"count": len(normal_val), "sha256": names_sha256(normal_val)},
        },
        "files": files,
        "warnings": [],
    }


def validate_manifest(root: str | Path, manifest: dict) -> None:
    """Raise ``ManifestError`` if any file, count or split differs from disk."""
    root = Path(root)
    problems: list[str] = []

    listed = {entry["path"]: entry for entry in manifest.get("files", [])}
    on_disk = {p.relative_to(root).as_posix() for p in root.rglob("*.png")}
    for missing in sorted(set(listed) - on_disk):
        problems.append(f"missing file: {missing}")
    for extra in sorted(on_disk - set(listed)):
        problems.append(f"unlisted file: {extra}")

    for rel, entry in sorted(listed.items()):
        path = root / rel
        if not path.is_file():
            continue
        if sha256_file(path) != entry["sha256"]:
            problems.append(f"hash mismatch: {rel}")
        if path.stat().st_size != entry["bytes"]:
            problems.append(f"size mismatch: {rel}")

    for split_name, split in manifest.get("splits", {}).items():
        if split["count"] <= 0:
            problems.append(f"empty split: {split_name}")

    if problems:
        preview = "\n".join(f"  - {p}" for p in problems[:10])
        raise ManifestError(f"{len(problems)} manifest problem(s):\n{preview}")


def write_manifest(manifest: dict, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _png_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise DatasetError(f"missing directory: {directory}")
    files = sorted(directory.glob("*.png"))
    if not files:
        raise DatasetError(f"no PNG files in {directory}")
    return files


def _check_pairing(layout: Layout) -> None:
    for defect_type, images in layout.defects.items():
        expected = {f"{p.stem}_mask.png" for p in images}
        masks = (layout.root / "ground_truth" / defect_type)
        actual = {p.name for p in masks.glob("*.png")} if masks.is_dir() else set()
        if expected - actual:
            raise DatasetError(f"{defect_type}: masks missing for {sorted(expected - actual)[:3]}")
        if actual - expected:
            raise DatasetError(f"{defect_type}: masks without image: {sorted(actual - expected)[:3]}")


def _check_sizes(layout: Layout) -> None:
    sizes = {path: _header_size(path) for path in layout.all_paths}
    image_sizes = {path: size for path, size in sizes.items() if path not in _mask_paths(layout)}
    if len(set(image_sizes.values())) != 1:
        raise DatasetError(f"inconsistent image sizes: {sorted(set(image_sizes.values()))}")
    (image_size,) = set(image_sizes.values())
    for defect_type, masks in layout.masks.items():
        for mask in masks:
            if sizes[mask] != image_size:
                raise DatasetError(f"{defect_type}: mask {mask.name} is {sizes[mask]}, expected {image_size}")


def _mask_paths(layout: Layout) -> set[Path]:
    return {path for masks in layout.masks.values() for path in masks}


def _header_size(path: Path) -> tuple[int, int]:
    try:
        with Image.open(path) as image:
            return image.size
    except OSError as error:
        raise DatasetError(f"unreadable image: {path}") from error


def _check_counts(layout: Layout, expected: dict) -> None:
    observed = layout.counts
    for key in ("train_good", "test_good", "test_defect"):
        if key in expected and observed[key] != expected[key]:
            raise DatasetError(f"count {key}: observed {observed[key]}, expected {expected[key]}")
    for defect_type, count in expected.get("defect_dirs", {}).items():
        observed_count = len(layout.defects.get(defect_type, []))
        if observed_count != count:
            raise DatasetError(f"count {defect_type}: observed {observed_count}, expected {count}")
    for defect_type in layout.defects:
        if defect_type not in expected.get("defect_dirs", {}) and expected.get("defect_dirs"):
            raise DatasetError(f"unexpected defect directory: {defect_type}")
