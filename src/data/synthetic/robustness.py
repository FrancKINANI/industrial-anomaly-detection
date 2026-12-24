"""Synthetic robustness benchmark data (R1): perturbations of M2 normal/defect data.

The benchmark never opens the M1 test split or its masks. It derives all images
from the M2 split (launch seed 20260111) and the M2 synthetic defects with exact
masks (seed 20260112). Base images are MVTec ``train/good`` normals; all
perturbed images and annotations are declared ``synthetic_dataset``.

Protocol R1.1 adds an explicit calibration split made of the ``normal_val``
images not selected as evaluation bases. That calibration list is stored in the
manifest and must be disjoint from ``eval_bases``.

Usage:
    DATA_ROOT=/path/to/data python -m data.synthetic.robustness
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter
from skimage.color import lab2rgb, rgb2lab

from data.access import normal_image_paths
from data.manifest import sha256_file
from data.registry import get_dataset
from data.split import names_sha256
from data.synthetic.m2_defects import validate_manifest as validate_defect_manifest

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "robust" / "r1_1_config.yaml"
DEFAULT_OUT = REPO_ROOT / "outputs" / "datasets" / "synth-bottle-robust-v1.1"
DEFAULT_MANIFEST = REPO_ROOT / "data" / "manifests" / "synth-bottle-robust-v1.1.sha256.json"
M2_SPLIT = REPO_ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json"
M2_DEFECT_MANIFEST = REPO_ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1.sha256.json"
CONDITIONS = (
    "clean",
    "dark",
    "uneven_light",
    "low_contrast",
    "gaussian_noise",
    "blur",
    "combined",
)
PERTURBATIONS = tuple(name for name in CONDITIONS if name != "clean")
TREATMENTS = ("none", "illum_norm", "median3", "feature_illum_norm")


def _rng(seed: int, key: str) -> np.random.Generator:
    digest = hashlib.sha256(f"{seed}:{key}".encode("utf-8")).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "little"))


def _exposure(rgb: np.ndarray, factor: float) -> np.ndarray:
    return np.clip(rgb.astype(np.float64) * factor, 0.0, 255.0).astype(np.uint8)


def _uneven_light(rgb: np.ndarray, params: dict) -> np.ndarray:
    height, width = rgb.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    left = float(params.get("left", 0.55))
    right = float(params.get("right", 1.25))
    vignette = float(params.get("vignette", 0.30))
    horizontal = left + (right - left) * (xx / max(width - 1, 1))
    cx, cy = (width - 1) / 2.0, (height - 1) / 2.0
    rho2 = ((xx - cx) / max(cx, 1.0)) ** 2 + ((yy - cy) / max(cy, 1.0)) ** 2
    radial = 1.0 - vignette * np.minimum(1.0, rho2)
    gain = (horizontal * radial)[..., None]
    return np.clip(rgb.astype(np.float64) * gain, 0.0, 255.0).astype(np.uint8)


def _low_contrast(rgb: np.ndarray, params: dict) -> np.ndarray:
    factor = float(params.get("factor", 0.45))
    mean = rgb.astype(np.float64).mean(axis=(0, 1), keepdims=True)
    return np.clip(mean + factor * (rgb.astype(np.float64) - mean), 0.0, 255.0).astype(np.uint8)


def _noise(rgb: np.ndarray, sigma: float, seed: int, key: str) -> np.ndarray:
    rng = _rng(seed, key)
    noise = rng.normal(0.0, float(sigma), size=rgb.shape)
    return np.clip(rgb.astype(np.float64) + noise, 0.0, 255.0).astype(np.uint8)


def _blur(rgb: np.ndarray, sigma: float) -> np.ndarray:
    blurred = gaussian_filter(
        rgb.astype(np.float64), sigma=(float(sigma), float(sigma), 0.0), mode="nearest"
    )
    return np.clip(blurred, 0.0, 255.0).astype(np.uint8)


def apply_condition(
    rgb: np.ndarray,
    condition: str,
    params: dict | None,
    *,
    seed: int,
    key: str,
) -> np.ndarray:
    """Apply one declared perturbation deterministically; never touches masks."""
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition: {condition}")
    params = params or {}
    pixels = np.asarray(rgb, dtype=np.uint8)
    if pixels.ndim != 3 or pixels.shape[2] != 3:
        raise ValueError(f"expected RGB uint8 HxWx3, got {pixels.shape}")
    if condition == "clean":
        return pixels.copy()
    if condition == "dark":
        return _exposure(pixels, float(params.get("factor", 0.55)))
    if condition == "uneven_light":
        return _uneven_light(pixels, params)
    if condition == "low_contrast":
        return _low_contrast(pixels, params)
    if condition == "gaussian_noise":
        return _noise(pixels, float(params.get("sigma", 12.0)), seed, f"{key}:noise")
    if condition == "blur":
        return _blur(pixels, float(params.get("sigma", 1.5)))
    if condition == "combined":
        darkened = _exposure(pixels, float(params.get("exposure", 0.65)))
        blurred = _blur(darkened, float(params.get("blur_sigma", 1.0)))
        return _noise(
            blurred, float(params.get("noise_sigma", 8.0)), seed, f"{key}:combined_noise"
        )
    raise AssertionError(condition)


def illumination_normalize_lab(lab: np.ndarray, *, sigma_px: float = 25.0) -> np.ndarray:
    """Flatten large-scale luminance variations in CIE L*, keeping chroma a/b."""
    out = lab.astype(np.float64).copy()
    luminance = out[..., 0]
    low_frequency = gaussian_filter(luminance, sigma=float(sigma_px), mode="nearest")
    centre = float(np.median(luminance))
    out[..., 0] = np.clip(luminance - low_frequency + centre, 0.0, 100.0)
    return out


def apply_treatment(
    rgb: np.ndarray,
    treatment: str,
    *,
    illum_sigma_px: float = 25.0,
) -> np.ndarray:
    """Pixel-level preprocessing evaluated in R1 for M1 detectors."""
    if treatment == "none":
        return np.asarray(rgb, dtype=np.uint8).copy()
    if treatment == "median3":
        image = Image.fromarray(np.asarray(rgb, dtype=np.uint8), mode="RGB")
        return np.asarray(image.filter(ImageFilter.MedianFilter(size=3)), dtype=np.uint8)
    if treatment == "illum_norm":
        pixels = np.asarray(rgb, dtype=np.uint8)
        lab = rgb2lab(pixels.astype(np.float64) / 255.0)
        normalised = illumination_normalize_lab(lab, sigma_px=illum_sigma_px)
        converted = np.clip(lab2rgb(normalised), 0.0, 1.0)
        return np.round(converted * 255.0).astype(np.uint8)
    if treatment == "feature_illum_norm":
        raise ValueError("feature_illum_norm is applied to M2 region features, not pixels")
    raise ValueError(f"unknown treatment: {treatment}")


def select_bases(normal_val: list[str], count: int, seed: int) -> list[str]:
    """Deterministic balanced subset of M2 validation sources."""
    names = sorted(normal_val)
    if count > len(names):
        raise ValueError(f"asked {count} bases, only {len(names)} available")
    rng = np.random.default_rng(seed)
    indices = sorted(int(index) for index in rng.choice(len(names), size=count, replace=False))
    return [names[index] for index in indices]


def select_fit_augmentation(fit: list[str], count: int, seed: int) -> list[tuple[str, str]]:
    """Deterministic (source name, perturbation) pairs, balanced across conditions."""
    names = sorted(fit)
    if count > len(names):
        raise ValueError(f"asked {count} augmented copies, only {len(names)} fit images")
    rng = np.random.default_rng(seed)
    indices = sorted(int(index) for index in rng.choice(len(names), size=count, replace=False))
    selected = [names[index] for index in indices]
    return [(name, PERTURBATIONS[index % len(PERTURBATIONS)]) for index, name in enumerate(selected)]


def build_dataset(
    out_dir: str | Path,
    manifest_path: str | Path,
    *,
    config: dict,
    mvtec_root: str | Path,
    m2_defect_root: str | Path,
    split: dict,
    defect_manifest: dict,
) -> dict:
    """Write the R1 perturbation dataset and its versioned manifest."""
    out_dir = Path(out_dir)
    manifest_path = Path(manifest_path)
    mvtec_root = Path(mvtec_root)
    m2_defect_root = Path(m2_defect_root)
    condition_seed = int(config["seeds"]["condition"])
    conditions_cfg = config["conditions"]
    eval_cfg = config["eval"]
    fit_cfg = config["fit_augmentation"]

    bases = select_bases(split["normal_val"], int(eval_cfg["n_bases"]), int(config["seeds"]["eval_bases"]))
    calibration_bases = None
    if "n_calibration_bases" in eval_cfg:
        calibration_bases = sorted(set(split["normal_val"]) - set(bases))
        expected = int(eval_cfg["n_calibration_bases"])
        if len(calibration_bases) != expected:
            raise ValueError(
                f"asked {expected} calibration bases, got {len(calibration_bases)} "
                f"remaining after {len(bases)} evaluation bases"
            )
        if set(calibration_bases) & set(bases):
            raise AssertionError("calibration and evaluation bases must be disjoint")
    dataset_id = str(config.get("datasets", {}).get("robust", "synth-bottle-robust-v1"))
    version = str(config.get("version", "1.0"))
    defect_entries = {
        entry["source"]: [] for entry in defect_manifest.get("entries", [])
    }
    for entry in defect_manifest.get("entries", []):
        defect_entries.setdefault(entry["source"], []).append(entry)
    selected_defect_entries = []
    for base in bases:
        source_key = f"train/good/{base}"
        matched = sorted(defect_entries.get(source_key, []), key=lambda item: item["id"])
        if len(matched) != 3:
            raise ValueError(f"expected 3 synthetic defects for {source_key}, got {len(matched)}")
        selected_defect_entries.extend(matched)

    augmented = select_fit_augmentation(
        split["fit"], int(fit_cfg["n_images"]), int(config["seeds"]["fit_selection"])
    )

    for sub in ("fit_augmented", "eval", "masks"):
        shutil.rmtree(out_dir / sub, ignore_errors=True)
    entries = []
    files = []

    def _add_file(path: Path, kind: str, entry: dict | None = None) -> None:
        relative = path.relative_to(out_dir).as_posix()
        digest = sha256_file(path)
        files.append({"path": relative, "sha256": digest, "bytes": path.stat().st_size, "kind": kind})
        if entry is not None:
            entry["image_sha256" if kind != "mask" else "mask_sha256"] = digest

    # Training augmentation: one perturbed copy for a balanced subset of fit normals.
    for index, (name, condition) in enumerate(augmented):
        source = normal_image_paths(mvtec_root, [f"train/good/{name}"])[0]
        with Image.open(source) as handle:
            rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8)
        modified = apply_condition(
            rgb,
            condition,
            conditions_cfg.get(condition, {}),
            seed=condition_seed,
            key=f"fit:{name}:{condition}",
        )
        relative = Path("fit_augmented") / condition / name
        path = out_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(modified, mode="RGB").save(path)
        entry = {
            "kind": "fit_augmented",
            "source": f"train/good/{name}",
            "condition": condition,
            "image_path": relative.as_posix(),
        }
        _add_file(path, "image", entry)
        entries.append(entry)

    # Evaluation: selected normals and their 3 synthetic defects, under all conditions.
    for condition in CONDITIONS:
        params = conditions_cfg.get(condition, {})
        for base in bases:
            source = normal_image_paths(mvtec_root, [f"train/good/{base}"])[0]
            with Image.open(source) as handle:
                rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8)
            modified = apply_condition(
                rgb,
                condition,
                params,
                seed=condition_seed,
                key=f"eval-normal:{base}:{condition}",
            )
            relative = Path("eval") / condition / "normal" / base
            path = out_dir / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(modified, mode="RGB").save(path)
            entry = {
                "kind": "eval_normal",
                "id": f"normal/{base}",
                "type": "normal",
                "source": f"train/good/{base}",
                "condition": condition,
                "image_path": relative.as_posix(),
                "mask_pixels": 0,
            }
            _add_file(path, "image", entry)
            entries.append(entry)

        for defect in selected_defect_entries:
            source_image = m2_defect_root / defect["image_path"]
            source_mask = m2_defect_root / defect["mask_path"]
            with Image.open(source_image) as handle:
                rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8)
            modified = apply_condition(
                rgb,
                condition,
                params,
                seed=condition_seed,
                key=f"eval-defect:{defect['id']}:{condition}",
            )
            base_name = Path(defect["source"]).name
            defect_type = defect["type"]
            relative = Path("eval") / condition / defect_type / base_name
            path = out_dir / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(modified, mode="RGB").save(path)
            mask_relative = Path("masks") / condition / defect_type / f"{Path(base_name).stem}_mask.png"
            mask_path = out_dir / mask_relative
            mask_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source_mask, mask_path)
            if sha256_file(mask_path) != defect["mask_sha256"]:
                raise ValueError(f"copied mask hash mismatch for {defect['id']}")
            mask_digest = sha256_file(mask_path)
            entry = {
                "kind": "eval_defect",
                "id": f"{condition}/{defect['id']}",
                "source_id": defect["id"],
                "type": defect_type,
                "source": defect["source"],
                "condition": condition,
                "image_path": relative.as_posix(),
                "mask_path": mask_relative.as_posix(),
                "mask_sha256": mask_digest,
                "mask_pixels": int(defect["mask_pixels"]),
            }
            _add_file(path, "image", entry)
            files.append(
                {
                    "path": mask_relative.as_posix(),
                    "sha256": mask_digest,
                    "bytes": mask_path.stat().st_size,
                    "kind": "mask",
                }
            )
            entries.append(entry)

    manifest = {
        "dataset_id": dataset_id,
        "version": version,
        "source": "mvtec_ad + generated",
        "license": "CC-BY-NC-SA-4.0",
        "generator": "src/data/synthetic/robustness.py",
        "seed": condition_seed,
        "base_split_dataset_id": "mvtec-bottle-m2-v1",
        "split_seed": int(split["seed"]),
        "split_sha256": {
            "fit": split["fit_sha256"],
            "normal_val": split["normal_val_sha256"],
        },
        "defect_seed": int(defect_manifest["seed"]),
        "defect_manifest_sha256": sha256_file(M2_DEFECT_MANIFEST),
        "conditions": {name: conditions_cfg.get(name, {}) for name in CONDITIONS},
        "treatments": {
            "m1": list(config["treatments"]["m1"]),
            "m2": list(config["treatments"]["m2"]),
            "illum_norm_sigma_px": float(config["treatments"]["illum_norm"]["sigma_px"]),
            "median3_size": int(config["treatments"]["median3"]["size"]),
        },
        "eval_bases": bases,
        **(
            {"calibration_bases": calibration_bases}
            if calibration_bases is not None
            else {}
        ),
        "fit_augmented_sources": [f"train/good/{name}" for name, _ in augmented],
        "counts": {
            "fit_augmented": len(augmented),
            "eval_normal": sum(1 for entry in entries if entry["kind"] == "eval_normal"),
            "eval_defect": sum(1 for entry in entries if entry["kind"] == "eval_defect"),
            "total_images": sum(1 for entry in entries),
            "masks": sum(1 for entry in entries if entry["kind"] == "eval_defect"),
        },
        "entries": entries,
        "files": files,
    }
    if len(bases) != int(eval_cfg["n_bases"]):
        raise AssertionError("unexpected base selection size")
    if names_sha256(split["fit"]) != split["fit_sha256"]:
        raise ValueError("M2 fit split hash mismatch")
    if names_sha256(split["normal_val"]) != split["normal_val_sha256"]:
        raise ValueError("M2 normal_val split hash mismatch")

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def validate_dataset(out_dir: str | Path, manifest: dict) -> None:
    out_dir = Path(out_dir)
    counts = manifest.get("counts", {})
    entries = manifest.get("entries", [])
    if counts.get("total_images") != len(entries):
        raise ValueError("total_images does not match entries")
    if counts.get("fit_augmented") != sum(1 for e in entries if e["kind"] == "fit_augmented"):
        raise ValueError("fit_augmented count mismatch")
    if counts.get("eval_normal") != sum(1 for e in entries if e["kind"] == "eval_normal"):
        raise ValueError("eval_normal count mismatch")
    if counts.get("eval_defect") != sum(1 for e in entries if e["kind"] == "eval_defect"):
        raise ValueError("eval_defect count mismatch")
    listed = {item["path"]: item["sha256"] for item in manifest.get("files", [])}
    on_disk = {
        path.relative_to(out_dir).as_posix()
        for path in out_dir.rglob("*.png")
    }
    if set(listed) != on_disk:
        raise ValueError(
            f"robustness files differ: missing={sorted(set(listed) - on_disk)[:3]}, "
            f"extra={sorted(on_disk - set(listed))[:3]}"
        )
    for relative, digest in listed.items():
        if sha256_file(out_dir / relative) != digest:
            raise ValueError(f"hash mismatch: {relative}")
    eval_bases = manifest.get("eval_bases", [])
    if len(eval_bases) != len(set(eval_bases)):
        raise ValueError("duplicate eval_bases in manifest")
    observed_eval_bases = {
        entry["source"].removeprefix("train/good/")
        for entry in entries
        if entry["kind"] == "eval_normal"
    }
    if observed_eval_bases != set(eval_bases):
        raise ValueError("eval_normal sources do not match manifest eval_bases")
    if "calibration_bases" in manifest:
        calibration_bases = manifest["calibration_bases"]
        if not calibration_bases:
            raise ValueError("calibration_bases must not be empty")
        if len(calibration_bases) != len(set(calibration_bases)):
            raise ValueError("duplicate calibration_bases in manifest")
        overlap = sorted(set(calibration_bases) & set(eval_bases))
        if overlap:
            raise ValueError(f"calibration/evaluation base overlap: {overlap}")
    for entry in entries:
        if entry.get("source", "").startswith("train/good/"):
            continue
        raise ValueError(f"non-normal source: {entry.get('source')}")
    for entry in entries:
        if entry["condition"] not in CONDITIONS:
            raise ValueError(f"unknown condition: {entry['condition']}")
        if entry["kind"] == "eval_defect":
            mask_path = out_dir / entry["mask_path"]
            if not mask_path.is_file():
                raise ValueError(f"missing mask: {entry['mask_path']}")
            if sha256_file(mask_path) != entry["mask_sha256"]:
                raise ValueError(f"mask hash mismatch: {entry['mask_path']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--registry", default=str(REPO_ROOT / "data" / "registry.yaml"))
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    args = parser.parse_args(argv)
    if not args.data_root:
        parser.error("--data-root or DATA_ROOT is required")
    config = yaml.safe_load(Path(args.config).read_text())
    base_entry = get_dataset(args.registry, config["datasets"]["base"], args.data_root)
    robust_entry = get_dataset(args.registry, config["datasets"]["robust"], args.data_root)
    defect_root = REPO_ROOT / "outputs" / "datasets" / "mvtec-bottle-m2-v1"
    split = json.loads(M2_SPLIT.read_text())
    defect_manifest = json.loads(M2_DEFECT_MANIFEST.read_text())
    validate_defect_manifest(defect_root, defect_manifest)
    if split["dataset_id"] != config["datasets"]["base"]:
        raise ValueError("M2 split file does not belong to the declared base dataset")
    if Path(robust_entry["root"]).resolve() != Path(args.out).resolve():
        raise ValueError("registry robust root does not match --out")
    manifest = build_dataset(
        args.out,
        args.manifest,
        config=config,
        mvtec_root=base_entry["root"],
        m2_defect_root=defect_root,
        split=split,
        defect_manifest=defect_manifest,
    )
    validate_dataset(args.out, manifest)
    print(json.dumps({"manifest": args.manifest, "counts": manifest["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
