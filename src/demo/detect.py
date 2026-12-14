"""Offline M1 demonstration: one image in, one score and one heatmap out.

The detector is fitted on the frozen 167-image fit split only; the test split is
never read. Fitted detectors are cached so a demo does not refit PatchCore.

Usage:
    python -m demo.detect --image ~/data/mvtec/bottle/test/broken_large/000.png \
        --method patchcore-lite --out outputs/demo/broken_large_000.png
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from det.factory import build_detector

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_freeze(path: Path) -> tuple[dict, str]:
    """Load the frozen M1 configuration and verify its sidecar hash."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    sidecar = path.with_suffix(".sha256")
    expected = sidecar.read_text().split()[0]
    if digest != expected:
        raise ValueError(f"{path} does not match {sidecar}; refusing to score")
    return json.loads(path.read_text()), digest


def decide(score: float, tau: float) -> dict:
    """Image-level decision; ties are anomalous, as in the evaluation."""
    return {
        "score": float(score),
        "tau_img": float(tau),
        "anomalous": bool(score >= tau),
        "ratio": float(score / tau) if tau else float("nan"),
    }


def render_overlay(base_rgb: np.ndarray, score_map: np.ndarray, tau_pix: float) -> np.ndarray:
    """Three panels side by side: image, jet heatmap, pixels above ``tau_pix``."""
    import cv2

    height, width = score_map.shape
    if base_rgb.shape[:2] != (height, width):
        base_rgb = np.asarray(
            Image.fromarray(base_rgb).resize((width, height), Image.BILINEAR), dtype=np.uint8
        )
    span = max(float(score_map.max()) - float(score_map.min()), 1e-9)
    normalised = np.clip((score_map - score_map.min()) / span, 0.0, 1.0)
    heat = cv2.applyColorMap((normalised * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    blended = (0.55 * base_rgb.astype(np.float32) + 0.45 * heat.astype(np.float32)).astype(np.uint8)
    mask = np.repeat(((score_map >= tau_pix).astype(np.uint8) * 255)[:, :, None], 3, axis=2)
    return np.hstack([base_rgb, blended, mask])


def _cache_path(cache_dir: Path, method: str, freeze_digest: str) -> Path:
    return cache_dir / f"{method}-{freeze_digest[:12]}.joblib"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--method", choices=["hog-lbp", "resnet-nn", "patchcore-lite"], default="patchcore-lite")
    parser.add_argument("--freeze", type=Path, default=REPO_ROOT / "configs" / "det" / "m1_freeze.json")
    parser.add_argument("--registry", type=Path, default=REPO_ROOT / "data" / "registry.yaml")
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument("--cache-dir", type=Path, default=REPO_ROOT / "outputs" / "cache")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args(argv)

    import joblib

    from data.registry import get_dataset

    freeze, digest = load_freeze(args.freeze)
    spec = freeze["methods"][args.method]
    entry = get_dataset(str(args.registry), freeze["dataset_id"], args.data_root)
    root = Path(entry["root"])
    split_path = REPO_ROOT / entry["manifest"]
    split = json.loads(split_path.with_name(f"{freeze['dataset_id']}-split.json").read_text())
    fit_paths = [root / "train" / "good" / name for name in split["fit"]]

    cache = _cache_path(args.cache_dir, args.method, digest)
    if cache.exists() and not args.no_cache:
        detector = joblib.load(cache)
    else:
        config = spec["config"]
        detector = build_detector(
            args.method,
            config,
            nu=float(config["nu"]) if config.get("nu") is not None else 0.1,
            features=str(config["features"]) if config.get("features") else "full",
        )
        detector.fit(fit_paths)
        if not args.no_cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(detector, cache)

    result = detector.score([args.image])[0]
    decision = decide(result.score, float(spec["tau_img"]))
    pixels_above = float((result.map >= float(spec["tau_pix"])).mean())
    decision["fraction_above_tau_pix"] = round(pixels_above, 6)
    decision["method"] = args.method
    decision["detector"] = detector.metadata()["name"]

    with Image.open(args.image) as handle:
        base = np.asarray(handle.convert("RGB").resize((result.map.shape[1], result.map.shape[0])), dtype=np.uint8)
    out = args.out or REPO_ROOT / "outputs" / "demo" / f"{args.method}_{args.image.stem}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(render_overlay(base, result.map, float(spec["tau_pix"]))).save(out)
    decision["figure"] = str(out)

    print(json.dumps(decision, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
