"""Synthetic geometric segmentation set with exact boundaries (M2-E1).

100 images, 512x512, flat/gradient/textured shapes on a textured background.
Each image ships an RGB PNG and a uint16 label map (0 = background, 1..N shapes).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.color import rgb2lab
from skimage.draw import polygon

from data.manifest import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SEED = 20260113
N_IMAGES = 100
SIZE = 512


def _polygon_points(kind: str, cx: float, cy: float, radius: float, angle: float) -> np.ndarray:
    if kind == "triangle":
        angles = angle + np.array([0.0, 2.0 * np.pi / 3.0, 4.0 * np.pi / 3.0])
        radii = np.array([radius, radius, radius])
    else:  # rectangle
        angles = angle + np.array([0.0, 0.5 * np.pi, np.pi, 1.5 * np.pi]) + np.pi / 4.0
        radii = np.array([radius, radius, radius, radius]) * np.array([1.0, 0.72, 1.0, 0.72])
    return np.stack([cx + radii * np.cos(angles), cy + radii * np.sin(angles)], axis=1)


def render_geom_image(rng: np.random.Generator, size: int = SIZE) -> tuple[np.ndarray, np.ndarray]:
    height = width = int(size)
    yy, xx = np.mgrid[0:height, 0:width]
    bg_color = rng.uniform(60.0, 190.0, size=3)
    gx, gy = rng.normal(size=2)
    gradient = ((xx / width - 0.5) * gx + (yy / height - 0.5) * gy) * rng.uniform(15.0, 45.0)
    stripes = rng.uniform(4.0, 12.0) * np.sin(
        (xx * np.cos(rng.uniform(0, np.pi)) + yy * np.sin(rng.uniform(0, np.pi)))
        / rng.uniform(18.0, 45.0)
    )
    noise = rng.normal(0.0, 2.5, size=(height, width))
    background = np.clip(bg_color[None, None, :] + (gradient + stripes + noise)[:, :, None], 0, 255)
    rgb = background.astype(np.uint8)
    labels = np.zeros((height, width), dtype=np.uint16)

    n_shapes = int(rng.integers(3, 7))
    placed: list[tuple[float, float, float, float]] = []
    for shape_id in range(1, n_shapes + 1):
        for _ in range(300):
            margin = 22.0
            cx = float(rng.uniform(margin + 60, width - margin - 60))
            cy = float(rng.uniform(margin + 60, height - margin - 60))
            radius = float(rng.uniform(32.0, 105.0))
            if any(
                np.hypot(cx - px, cy - py) < radius + pr + 12.0
                for px, py, pr, _ in placed
            ):
                continue
            kind = str(rng.choice(["triangle", "rectangle", "ellipse"]))
            angle = float(rng.uniform(0.0, 2.0 * np.pi))
            if kind == "ellipse":
                aspect = float(rng.uniform(0.65, 1.35))
                rr, cc = np.mgrid[0:height, 0:width]
                dx, dy = rr - cy, cc - cx
                ca, sa = np.cos(angle), np.sin(angle)
                u = ca * dx + sa * dy
                v = -sa * dx + ca * dy
                shape_mask = (u / radius) ** 2 + (v / (radius * aspect)) ** 2 <= 1.0
            else:
                points = _polygon_points(kind, cx, cy, radius, angle)
                rows, cols = polygon(points[:, 1], points[:, 0], shape=(height, width))
                shape_mask = np.zeros((height, width), dtype=bool)
                shape_mask[rows, cols] = True
            if not shape_mask.any() or np.logical_and(shape_mask, labels > 0).any():
                continue
            # enforce visible contrast against the local background colour
            base = rng.uniform(30.0, 225.0, size=3)
            current_lab = rgb2lab(background[shape_mask].mean(axis=0)[None, None, :] / 255.0)[0, 0]
            base_lab = rgb2lab(base[None, None, :] / 255.0)[0, 0]
            if np.linalg.norm(current_lab - base_lab) < 18.0:
                continue
            shade = (
                rng.uniform(-18.0, 18.0)
                * ((xx[shape_mask] - cx) / max(radius, 1.0))
                + rng.uniform(-12.0, 12.0)
                * ((yy[shape_mask] - cy) / max(radius, 1.0))
            )
            texture = rng.uniform(0.0, 10.0) * np.sin(
                rng.uniform(0.05, 0.18) * xx[shape_mask] + rng.uniform(0.0, np.pi)
            )
            fill = np.clip(base[None, :] + (shade + texture)[:, None], 0, 255).astype(np.uint8)
            rgb[shape_mask] = fill
            labels[shape_mask] = shape_id
            placed.append((cx, cy, radius, shape_id))
            break
    return rgb, labels


def build_dataset(
    out_dir: str | Path, manifest_path: str | Path, seed: int = DEFAULT_SEED, n_images: int = N_IMAGES
) -> dict:
    out_dir = Path(out_dir)
    images_dir = out_dir / "images"
    labels_dir = out_dir / "labels"
    images_dir.mkdir(parents=True, exist_ok=True)
    labels_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    files = []
    for index in range(n_images):
        rgb, labels = render_geom_image(rng)
        name = f"img_{index:03d}.png"
        image_path = images_dir / name
        label_path = labels_dir / name
        Image.fromarray(rgb, mode="RGB").save(image_path)
        Image.fromarray(labels).save(label_path)
        for kind, path in (("image", image_path), ("label", label_path)):
            files.append(
                {
                    "kind": kind,
                    "path": path.relative_to(out_dir).as_posix(),
                    "sha256": sha256_file(path),
                    "bytes": path.stat().st_size,
                }
            )
    manifest = {
        "dataset_id": "synth-seg-geom-v1",
        "version": "1.0",
        "source": "generated",
        "license": "internal",
        "generator": "src/data/synthetic/geom_shapes.py",
        "seed": seed,
        "size_px": SIZE,
        "counts": {"images": n_images, "labels": n_images},
        "files": files,
    }
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def validate_dataset(out_dir: str | Path, manifest: dict) -> None:
    out_dir = Path(out_dir)
    listed = {entry["path"] for entry in manifest.get("files", [])}
    on_disk = {
        p.relative_to(out_dir).as_posix()
        for p in out_dir.rglob("*.png")
    }
    if listed != on_disk:
        raise ValueError(f"geometry dataset files differ: missing={sorted(listed - on_disk)[:3]}, "
                         f"extra={sorted(on_disk - listed)[:3]}")
    for entry in manifest["files"]:
        path = out_dir / entry["path"]
        if sha256_file(path) != entry["sha256"]:
            raise ValueError(f"hash mismatch: {entry['path']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(REPO_ROOT / "data" / "synthetic" / "geom"))
    parser.add_argument(
        "--manifest",
        default=str(REPO_ROOT / "data" / "manifests" / "synth-seg-geom-v1.sha256.json"),
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--images", type=int, default=N_IMAGES)
    args = parser.parse_args(argv)
    manifest = build_dataset(args.out, args.manifest, seed=args.seed, n_images=args.images)
    validate_dataset(args.out, manifest)
    print(f"generated {manifest['counts']['images']} geometric images -> {args.out}")
    print(f"wrote {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
