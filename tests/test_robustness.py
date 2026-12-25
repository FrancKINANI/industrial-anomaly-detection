import copy
import json
from pathlib import Path

import numpy as np
import pytest
import yaml
from PIL import Image

from data.manifest import sha256_file
from data.split import names_sha256
from data.synthetic.robustness import (
    CONDITIONS,
    PERTURBATIONS,
    apply_condition,
    apply_treatment,
    build_dataset,
    select_bases,
    select_fit_augmentation,
    validate_dataset,
)
from evaluation.run_robust import (
    _aggregate_tables,
    _bootstrap_auroc,
    _calibrate_thresholds,
    _calibration_bases,
    _proposal_stats,
)

ROOT = Path(__file__).resolve().parents[1]


def _pattern(seed: int, size: int = 32) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = np.linspace(40, 210, size, dtype=np.float64)
    image = base[None, :, None] + rng.normal(0, 12, size=(size, size, 3))
    return np.clip(image, 0, 255).astype(np.uint8)


def test_conditions_and_treatments_are_deterministic():
    rgb = _pattern(0)
    params = {
        "dark": {"factor": 0.55},
        "uneven_light": {"left": 0.55, "right": 1.25, "vignette": 0.30},
        "low_contrast": {"factor": 0.45},
        "gaussian_noise": {"sigma": 12.0},
        "blur": {"sigma": 1.5},
        "combined": {"exposure": 0.65, "blur_sigma": 1.0, "noise_sigma": 8.0},
    }
    for condition in CONDITIONS:
        first = apply_condition(
            rgb, condition, params.get(condition, {}), seed=20260131, key=f"img:{condition}"
        )
        second = apply_condition(
            rgb, condition, params.get(condition, {}), seed=20260131, key=f"img:{condition}"
        )
        assert first.shape == rgb.shape and first.dtype == np.uint8
        assert np.array_equal(first, second)
        if condition == "clean":
            assert np.array_equal(first, rgb)
        else:
            assert not np.array_equal(first, rgb)
    noisy_a = apply_condition(rgb, "gaussian_noise", {"sigma": 12.0}, seed=1, key="a")
    noisy_b = apply_condition(rgb, "gaussian_noise", {"sigma": 12.0}, seed=2, key="a")
    assert not np.array_equal(noisy_a, noisy_b)
    with pytest.raises(ValueError):
        apply_condition(rgb, "unknown", {}, seed=1, key="a")
    with pytest.raises(ValueError):
        apply_condition(rgb[..., 0], "clean", {}, seed=1, key="a")

    assert np.array_equal(apply_treatment(rgb, "none"), rgb)
    for treatment in ("illum_norm", "median3"):
        treated = apply_treatment(rgb, treatment, illum_sigma_px=25.0)
        assert treated.shape == rgb.shape and treated.dtype == np.uint8
        again = apply_treatment(rgb, treatment, illum_sigma_px=25.0)
        assert np.array_equal(treated, again)
    with pytest.raises(ValueError):
        apply_treatment(rgb, "feature_illum_norm")


def test_versioned_robust_manifest_matches_frozen_protocol():
    manifest = json.loads(
        (ROOT / "data" / "manifests" / "synth-bottle-robust-v1.sha256.json").read_text()
    )
    split = json.loads((ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json").read_text())
    config = yaml.safe_load((ROOT / "configs" / "robust" / "r1_config.yaml").read_text())
    assert manifest["dataset_id"] == "synth-bottle-robust-v1"
    assert manifest["license"] == "CC-BY-NC-SA-4.0"
    assert manifest["seed"] == config["seeds"]["condition"] == 20260131
    assert manifest["base_split_dataset_id"] == "mvtec-bottle-m2-v1"
    assert manifest["split_seed"] == split["seed"] == 20260111
    assert manifest["defect_seed"] == 20260112
    assert manifest["counts"] == {
        "fit_augmented": 84,
        "eval_normal": 98,
        "eval_defect": 294,
        "total_images": 476,
        "masks": 294,
    }
    files = manifest["files"]
    assert len(files) == 770
    assert sum(1 for item in files if item["kind"] == "image") == 476
    assert sum(1 for item in files if item["kind"] == "mask") == 294
    entries = manifest["entries"]
    assert len(entries) == 476
    assert len(manifest["eval_bases"]) == 14
    assert set(manifest["eval_bases"]) <= set(split["normal_val"])
    assert len(manifest["fit_augmented_sources"]) == 84
    assert {source.removeprefix("train/good/") for source in manifest["fit_augmented_sources"]} <= set(
        split["fit"]
    )
    assert all(entry["source"].startswith("train/good/") for entry in entries)
    assert all(entry["condition"] in CONDITIONS for entry in entries)
    for item in files:
        parts = Path(item["path"]).parts
        assert "test" not in parts and "ground_truth" not in parts
    for condition in CONDITIONS:
        normals = [
            entry
            for entry in entries
            if entry["kind"] == "eval_normal" and entry["condition"] == condition
        ]
        defects = [
            entry
            for entry in entries
            if entry["kind"] == "eval_defect" and entry["condition"] == condition
        ]
        assert len(normals) == 14
        assert len(defects) == 42
        assert all("mask_sha256" in entry and entry["mask_pixels"] > 0 for entry in defects)
    augmented = [entry for entry in entries if entry["kind"] == "fit_augmented"]
    assert len(augmented) == 84
    assert {entry["condition"] for entry in augmented} == set(PERTURBATIONS)
    per_condition = {condition: 0 for condition in PERTURBATIONS}
    for entry in augmented:
        per_condition[entry["condition"]] += 1
    assert per_condition == {condition: 14 for condition in PERTURBATIONS}


def test_r11_manifest_has_disjoint_calibration_split_and_same_images():
    old_manifest = json.loads(
        (ROOT / "data" / "manifests" / "synth-bottle-robust-v1.sha256.json").read_text()
    )
    manifest = json.loads(
        (ROOT / "data" / "manifests" / "synth-bottle-robust-v1.1.sha256.json").read_text()
    )
    split = json.loads((ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json").read_text())
    config = yaml.safe_load((ROOT / "configs" / "robust" / "r1_1_config.yaml").read_text())
    assert manifest["dataset_id"] == config["datasets"]["robust"] == "synth-bottle-robust-v1.1"
    assert manifest["version"] == config["version"] == "1.1"
    assert manifest["seed"] == config["seeds"]["condition"] == 20260131
    assert manifest["counts"] == old_manifest["counts"] == {
        "fit_augmented": 84,
        "eval_normal": 98,
        "eval_defect": 294,
        "total_images": 476,
        "masks": 294,
    }
    assert len(manifest["files"]) == len(old_manifest["files"]) == 770
    assert manifest["eval_bases"] == old_manifest["eval_bases"]
    calibration = manifest["calibration_bases"]
    assert len(calibration) == config["eval"]["n_calibration_bases"] == 28
    assert len(set(calibration)) == 28
    assert set(calibration).isdisjoint(manifest["eval_bases"])
    assert set(calibration) | set(manifest["eval_bases"]) == set(split["normal_val"])
    assert set(calibration).isdisjoint(split["fit"])
    # R1.1 changes the calibration split, not the generated images/masks.
    old_files = {item["path"]: item["sha256"] for item in old_manifest["files"]}
    new_files = {item["path"]: item["sha256"] for item in manifest["files"]}
    assert new_files == old_files


def test_calibration_bases_reject_missing_or_overlapping_split():
    split = json.loads((ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json").read_text())
    old_manifest = json.loads(
        (ROOT / "data" / "manifests" / "synth-bottle-robust-v1.sha256.json").read_text()
    )
    old_config = yaml.safe_load((ROOT / "configs" / "robust" / "r1_config.yaml").read_text())
    manifest = json.loads(
        (ROOT / "data" / "manifests" / "synth-bottle-robust-v1.1.sha256.json").read_text()
    )
    config = yaml.safe_load((ROOT / "configs" / "robust" / "r1_1_config.yaml").read_text())
    with pytest.raises(ValueError, match="no calibration_bases"):
        _calibration_bases(old_manifest, split, old_config)
    bases = _calibration_bases(manifest, split, config)
    assert bases == sorted(manifest["calibration_bases"])
    assert len(bases) == 28
    overlapping = dict(manifest)
    overlapping["calibration_bases"] = [
        *manifest["calibration_bases"],
        manifest["eval_bases"][0],
    ]
    with pytest.raises(ValueError, match="overlap"):
        _calibration_bases(overlapping, split, config)
    wrong_count = copy.deepcopy(manifest)
    wrong_count["calibration_bases"] = wrong_count["calibration_bases"][:-1]
    with pytest.raises(ValueError, match="expected 28 calibration bases"):
        _calibration_bases(wrong_count, split, config)


def test_selection_helpers_are_deterministic_and_balanced():
    normal_val = [f"{index:03d}.png" for index in range(42)]
    bases = select_bases(normal_val, 14, seed=20260131)
    assert len(bases) == 14 and len(set(bases)) == 14
    assert bases == select_bases(normal_val, 14, seed=20260131)
    assert set(bases) <= set(normal_val)
    with pytest.raises(ValueError):
        select_bases(normal_val, 43, seed=20260131)

    fit = [f"{index:03d}.png" for index in range(167)]
    augmented = select_fit_augmentation(fit, 84, seed=20260131)
    assert augmented == select_fit_augmentation(fit, 84, seed=20260131)
    assert len(augmented) == 84
    assert {name for name, _ in augmented} <= set(fit)
    counts = {condition: 0 for condition in PERTURBATIONS}
    for _, condition in augmented:
        counts[condition] += 1
    assert counts == {condition: 14 for condition in PERTURBATIONS}
    with pytest.raises(ValueError):
        select_fit_augmentation(fit, 168, seed=20260131)


def test_build_robustness_dataset_on_tiny_fixture(tmp_path):
    rng = np.random.default_rng(7)
    mvtec = tmp_path / "bottle"
    (mvtec / "train" / "good").mkdir(parents=True)
    names = [f"{index:03d}.png" for index in range(10)]
    for index, name in enumerate(names):
        Image.fromarray(_pattern(index), mode="RGB").save(mvtec / "train" / "good" / name)
    fit, normal_val = names[:6], names[6:]
    split = {
        "seed": 20260111,
        "fit": fit,
        "normal_val": normal_val,
        "fit_sha256": names_sha256(fit),
        "normal_val_sha256": names_sha256(normal_val),
    }
    defect_root = tmp_path / "defects"
    defect_entries = []
    for base in normal_val:
        with Image.open(mvtec / "train" / "good" / base) as handle:
            rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8).copy()
        for defect_type in ("scratch", "blob", "tint"):
            mask = np.zeros(rgb.shape[:2], dtype=bool)
            mask[8:16, 8:16] = True
            image = rgb.copy()
            image[mask] = np.clip(image[mask].astype(int) + 50, 0, 255).astype(np.uint8)
            image_rel = Path("images") / defect_type / base
            mask_rel = Path("masks") / defect_type / f"{Path(base).stem}_mask.png"
            (defect_root / image_rel).parent.mkdir(parents=True, exist_ok=True)
            (defect_root / mask_rel).parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(image, mode="RGB").save(defect_root / image_rel)
            Image.fromarray((mask.astype(np.uint8) * 255), mode="L").save(defect_root / mask_rel)
            defect_entries.append(
                {
                    "id": f"{defect_type}/{base}",
                    "source": f"train/good/{base}",
                    "type": defect_type,
                    "image_path": image_rel.as_posix(),
                    "mask_path": mask_rel.as_posix(),
                    "mask_sha256": sha256_file(defect_root / mask_rel),
                    "mask_pixels": int(mask.sum()),
                }
            )
    defect_manifest = {"seed": 20260112, "entries": defect_entries}
    config = {
        "seeds": {"condition": 11, "eval_bases": 13, "fit_selection": 17},
        "eval": {"n_bases": 2},
        "fit_augmentation": {"n_images": 4},
        "conditions": {condition: {} for condition in CONDITIONS},
        "treatments": {
            "m1": ["none"],
            "m2": ["raw"],
            "illum_norm": {"sigma_px": 25.0},
            "median3": {"size": 3},
        },
    }
    out_dir = tmp_path / "robust"
    manifest_path = tmp_path / "robust_manifest.json"
    manifest = build_dataset(
        out_dir,
        manifest_path,
        config=config,
        mvtec_root=mvtec,
        m2_defect_root=defect_root,
        split=split,
        defect_manifest=defect_manifest,
    )
    assert manifest["counts"] == {
        "fit_augmented": 4,
        "eval_normal": 14,
        "eval_defect": 42,
        "total_images": 60,
        "masks": 42,
    }
    assert len(manifest["files"]) == 102
    validate_dataset(out_dir, manifest)
    rebuilt = build_dataset(
        out_dir,
        manifest_path,
        config=config,
        mvtec_root=mvtec,
        m2_defect_root=defect_root,
        split=split,
        defect_manifest=defect_manifest,
    )
    assert rebuilt == manifest

    target = out_dir / manifest["entries"][0]["image_path"]
    target.write_bytes(target.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="hash mismatch"):
        validate_dataset(out_dir, manifest)


def test_m2_aggregation_and_proposal_stats():
    table = {
        "scores": np.array([2.0, 0.5, 1.5]),
        "areas": np.array([100.0, 100.0, 100.0]),
        "positives": np.array([80.0, 0.0, 0.0]),
    }
    auroc, ap = _aggregate_tables([table])
    assert 0.0 <= ap <= 1.0
    assert 0.0 <= auroc <= 1.0
    stats = _proposal_stats([table], [80], tau=1.0, iou_threshold=0.5)
    assert stats["total_proposals"] == 2
    assert stats["true_positive"] == 1
    assert stats["false_positive"] == 1
    assert stats["precision"] == 0.5
    assert stats["recall"] == 1.0
    assert stats["images_with_correct_proposal"] == 1
    assert stats["tau_region"] == 1.0


def test_calibrate_thresholds_separates_region_and_image_scales():
    rng = np.random.default_rng(0)
    scores = [rng.normal(0.0, 1.0, size=100) for _ in range(28)]
    pooled = np.concatenate(scores)
    maxima = np.array([float(scores_img.max()) for scores_img in scores])
    calibration = _calibrate_thresholds(scores, 0.95)
    assert calibration["tau_region"] == pytest.approx(
        np.quantile(pooled, 0.95, method="linear")
    )
    assert calibration["tau_image"] == pytest.approx(
        np.quantile(maxima, 0.95, method="linear")
    )
    # Max over ~100 regions is well above Q0.95 of individual region scores.
    assert calibration["tau_image"] > calibration["tau_region"]
    assert calibration["n_regions"] == 2800
    assert calibration["n_calibration_images"] == 28
    assert calibration["n_regions_at_or_above_tau_region"] == int(
        (pooled >= calibration["tau_region"]).sum()
    )
    assert calibration["n_images_at_or_above_tau_image"] == int(
        (maxima >= calibration["tau_image"]).sum()
    )
    assert calibration["calibration_eval_overlap"] == 0
    # At most ~5% of calibration images alert at tau_image, whereas the
    # region threshold lets almost every image with many regions alert.
    assert np.mean(maxima >= calibration["tau_image"]) <= 0.08
    assert np.mean(maxima >= calibration["tau_region"]) > 0.9
    with pytest.raises(ValueError):
        _calibrate_thresholds([], 0.95)
    with pytest.raises(ValueError):
        _calibrate_thresholds([np.array([])], 0.95)


def test_block_bootstrap_resamples_bases_and_is_deterministic():
    rng = np.random.default_rng(0)
    groups, labels, scores = [], [], []
    for base in range(14):
        name = f"base{base:02d}"
        groups.append(name)
        labels.append(0)
        scores.append(float(rng.normal(0.0, 1.0)))
        for _ in range(3):
            groups.append(name)
            labels.append(1)
            scores.append(float(rng.normal(0.5, 1.0)))
    first = _bootstrap_auroc(scores, labels, groups, iterations=200, seed=7)
    second = _bootstrap_auroc(scores, labels, groups, iterations=200, seed=7)
    assert first == second
    assert 0.0 <= first[0] <= first[1] <= 1.0
    assert _bootstrap_auroc(scores, labels, groups, iterations=200, seed=8) != first
    # All images in one block are always drawn together: the interval collapses.
    single = _bootstrap_auroc(scores, labels, ["one"] * len(scores), iterations=50, seed=7)
    assert single[0] == single[1]


def test_robust_code_never_references_m1_test_or_masks():
    forbidden = ("test/good", "test/broken", "ground_truth/", "m1_freeze", "sealed_eval")
    targets = [
        ROOT / "src" / "data" / "synthetic" / "robustness.py",
        ROOT / "src" / "evaluation" / "run_robust.py",
    ]
    for path in targets:
        text = path.read_text()
        for token in forbidden:
            assert token not in text, f"forbidden M1 test reference {token!r} in {path}"
