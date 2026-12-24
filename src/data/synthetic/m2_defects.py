"""M2 synthetic defects + exact masks on the 42 M2 normal evaluation images.

Source images are restricted to MVTec ``train/good`` through ``data.access``.
The test split and ground-truth masks of M1 are never referenced here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from skimage.color import lab2rgb, rgb2lab

from data.access import normal_image_paths
from data.manifest import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFECT_TYPES = ("scratch", "blob", "tint")
DEFAULT_SEED = 20260112


def _rng_for(seed: int, source_name: str, defect_type: str) -> np.random.Generator:
    digest = hashlib.sha256(f"{seed}:{source_name}:{defect_type}".encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "little"))


def _draw_mask(size: tuple[int, int], kind: str, rng: np.random.Generator) -> tuple[np.ndarray, dict]:
    width, height = size
    mask_image = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask_image)

    if kind == "scratch":
        length = float(rng.uniform(30.0, 150.0))
        line_width = int(rng.integers(1, 4))
        angle = float(rng.uniform(0.0, 2.0 * np.pi))
        margin = length / 2.0 + 4.0
        cx = float(rng.uniform(margin, width - margin))
        cy = float(rng.uniform(margin, height - margin))
        dx, dy = np.cos(angle) * length / 2.0, np.sin(angle) * length / 2.0
        draw.line(
            [(cx - dx, cy - dy), (cx + dx, cy + dy)],
            fill=255,
            width=line_width,
        )
        params = {
            "center": [round(cx, 2), round(cy, 2)],
            "angle_deg": round(float(np.degrees(angle)), 2),
            "length_px": round(length, 2),
            "width_px": line_width,
        }
    elif kind == "blob":
        major = float(rng.uniform(8.0, 40.0))
        eccentricity = float(rng.uniform(0.0, 0.7))
        minor = major * float(np.sqrt(1.0 - eccentricity**2))
        margin_x, margin_y = major / 2.0 + 4.0, minor / 2.0 + 4.0
        cx = float(rng.uniform(margin_x, width - margin_x))
        cy = float(rng.uniform(margin_y, height - margin_y))
        draw.ellipse(
            [cx - major / 2.0, cy - minor / 2.0, cx + major / 2.0, cy + minor / 2.0],
            fill=255,
        )
        params = {
            "center": [round(cx, 2), round(cy, 2)],
            "major_px": round(major, 2),
            "minor_px": round(minor, 2),
            "eccentricity": round(eccentricity, 3),
        }
    elif kind == "tint":
        radius = float(rng.uniform(20.0, 60.0))
        margin = radius + 3.0
        cx = float(rng.uniform(margin, width - margin))
        cy = float(rng.uniform(margin, height - margin))
        yy, xx = np.mgrid[0:height, 0:width]
        distance = np.hypot(xx - cx, yy - cy)
        mask = distance <= radius
        weights = np.exp(-(distance**2) / (2.0 * (radius / 2.0) ** 2))
        weights = np.where(mask, weights, 0.0)
        params = {
            "center": [round(cx, 2), round(cy, 2)],
            "radius_px": round(radius, 2),
            "sigma_px": round(radius / 2.0, 2),
        }
        return mask, weights, params
    else:
        raise ValueError(f"unknown defect type: {kind}")

    mask = np.asarray(mask_image) > 0
    if not mask.any():
        raise ValueError(f"empty mask generated for {kind}")
    return mask, mask.astype(np.float64), params


def _perturb_lab(
    rgb: np.ndarray,
    weights: np.ndarray,
    support: np.ndarray,
    target_de: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    original = rgb2lab(rgb.astype(np.float64) / 255.0)
    best = None
    for _ in range(8):
        direction = rng.normal(size=3)
        # keep mostly chromatic so clipping rarely blocks reaching target contrast
        direction[0] *= 0.5
        direction /= np.linalg.norm(direction)
        scale = target_de
        modified_rgb = rgb
        achieved = 0.0
        for _ in range(8):
            candidate = original + (scale * weights)[:, :, None] * direction
            candidate_rgb = np.clip(lab2rgb(candidate), 0.0, 1.0)
            modified = rgb.copy()
            modified[support] = np.round(candidate_rgb[support] * 255.0).astype(np.uint8)
            actual = rgb2lab(modified.astype(np.float64) / 255.0)
            achieved = float(np.linalg.norm(actual[support] - original[support], axis=-1).mean())
            if achieved <= 1e-6:
                scale *= 2.0
                continue
            scale *= target_de / achieved
            if abs(achieved - target_de) / target_de < 0.03:
                break
        error = abs(achieved - target_de)
        if best is None or error < best[2]:
            best = (modified, achieved, error)
        if error / target_de < 0.12:
            break
    if best is None:
        raise RuntimeError("could not reach target contrast")
    return best[0], best[1]


def generate_defect(
    rgb: np.ndarray, defect_type: str, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray, dict]:
    """Return ``(modified_rgb, mask, params)`` with exact binary mask."""
    if defect_type not in DEFECT_TYPES:
        raise ValueError(f"unknown defect type: {defect_type}")
    height, width = rgb.shape[:2]
    mask, weights, params = _draw_mask((width, height), defect_type, rng)
    target_de = float(
        rng.uniform(5.0, 15.0) if defect_type == "tint" else rng.uniform(10.0, 30.0)
    )
    modified, achieved_de = _perturb_lab(rgb, weights, mask, target_de, rng)
    if not np.array_equal(modified[~mask], rgb[~mask]):
        raise AssertionError("pixels outside the exact mask were modified")
    params.update({"target_de76": round(target_de, 2), "achieved_de76": round(achieved_de, 2)})
    return modified, mask, params


def build_manifest(
    mvtec_root: str | Path,
    split: dict,
    out_dir: str | Path,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Generate 3 defects per M2 evaluation image and return the manifest."""
    mvtec_root = Path(mvtec_root)
    out_dir = Path(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    (out_dir / "masks").mkdir(parents=True, exist_ok=True)

    entries = []
    by_type = {name: 0 for name in DEFECT_TYPES}
    for name in sorted(split["normal_val"]):
        relative = f"train/good/{name}"
        source_path = normal_image_paths(mvtec_root, [relative])[0]
        with Image.open(source_path) as handle:
            rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8)
        for defect_type in DEFECT_TYPES:
            rng = _rng_for(seed, name, defect_type)
            modified, mask, params = generate_defect(rgb, defect_type, rng)
            stem = Path(name).stem
            image_rel = Path("images") / defect_type / f"{stem}.png"
            mask_rel = Path("masks") / defect_type / f"{stem}_mask.png"
            image_path = out_dir / image_rel
            mask_path = out_dir / mask_rel
            image_path.parent.mkdir(parents=True, exist_ok=True)
            mask_path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(modified, mode="RGB").save(image_path)
            Image.fromarray((mask.astype(np.uint8) * 255), mode="L").save(mask_path)
            entries.append(
                {
                    "id": f"{defect_type}/{name}",
                    "source": relative,
                    "type": defect_type,
                    "params": params,
                    "image_path": image_rel.as_posix(),
                    "image_sha256": sha256_file(image_path),
                    "mask_path": mask_rel.as_posix(),
                    "mask_sha256": sha256_file(mask_path),
                    "mask_pixels": int(mask.sum()),
                }
            )
            by_type[defect_type] += 1

    return {
        "dataset_id": "mvtec-bottle-m2-v1",
        "version": "1.0",
        "source": "mvtec_ad + generated",
        "license": "CC-BY-NC-SA-4.0",
        "generator": "src/data/synthetic/m2_defects.py",
        "seed": seed,
        "split_seed": split.get("seed"),
        "split_sha256": {
            "fit": split.get("fit_sha256"),
            "normal_val": split.get("normal_val_sha256"),
        },
        "base_dataset": "mvtec-bottle-m2-v1",
        "counts": {
            "base_images": len(split["normal_val"]),
            "synthetic_images": len(entries),
            "by_type": by_type,
        },
        "entries": entries,
    }


def validate_manifest(out_dir: str | Path, manifest: dict) -> None:
    out_dir = Path(out_dir)
    if manifest.get("counts", {}).get("synthetic_images") != len(manifest.get("entries", [])):
        raise ValueError("synthetic image count does not match entries")
    for entry in manifest["entries"]:
        if not entry["source"].startswith("train/good/"):
            raise ValueError(f"non-normal source image: {entry['source']}")
        mask_path = out_dir / entry["mask_path"]
        image_path = out_dir / entry["image_path"]
        if sha256_file(mask_path) != entry["mask_sha256"]:
            raise ValueError(f"mask hash mismatch: {entry['mask_path']}")
        if sha256_file(image_path) != entry["image_sha256"]:
            raise ValueError(f"image hash mismatch: {entry['image_path']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument(
        "--split",
        default=str(REPO_ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json"),
    )
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "outputs" / "datasets" / "mvtec-bottle-m2-v1"),
    )
    parser.add_argument(
        "--manifest",
        default=str(REPO_ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1.sha256.json"),
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)

    if not args.data_root:
        parser.error("--data-root or DATA_ROOT is required")
    split = json.loads(Path(args.split).read_text())
    manifest = build_manifest(
        Path(args.data_root) / "mvtec" / "bottle", split, args.out, seed=args.seed
    )
    out_path = Path(args.manifest)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2) + "\n")
    validate_manifest(args.out, manifest)
    print(
        f"generated {manifest['counts']['synthetic_images']} synthetic defect images "
        f"({manifest['counts']['by_type']}) -> {args.out}"
    )
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
