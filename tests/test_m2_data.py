import json

import numpy as np
import pytest
from PIL import Image

from data.access import normal_image_paths
from data.manifest import sha256_file
from data.split import split_names
from data.synthetic.geom_shapes import build_dataset, render_geom_image, validate_dataset
from data.synthetic.m2_defects import (
    DEFECT_TYPES,
    _rng_for,
    build_manifest,
    generate_defect,
    validate_manifest,
)


def _normal_image(seed: int, size: int = 320) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = rng.integers(70, 170, size=3)
    image = np.clip(base + rng.normal(0, 4, size=(size, size, 3)), 0, 255).astype(np.uint8)
    return image


def test_generate_defect_keeps_pixels_outside_exact_mask():
    rgb = _normal_image(0)
    for index, defect_type in enumerate(DEFECT_TYPES):
        rng = _rng_for(20260112, "000.png", defect_type)
        modified, mask, params = generate_defect(rgb, defect_type, rng)
        assert mask.dtype == bool
        assert mask.any()
        assert modified.shape == rgb.shape and modified.dtype == np.uint8
        assert np.array_equal(modified[~mask], rgb[~mask])
        low, high = (5, 15) if defect_type == "tint" else (10, 30)
        assert low <= params["target_de76"] <= high
        assert params["achieved_de76"] > 0.5 * params["target_de76"]


def test_generate_defect_is_deterministic_per_type_and_source():
    rgb = _normal_image(1)
    first = generate_defect(rgb, "scratch", _rng_for(20260112, "001.png", "scratch"))
    second = generate_defect(rgb, "scratch", _rng_for(20260112, "001.png", "scratch"))
    other = generate_defect(rgb, "scratch", _rng_for(20260112, "002.png", "scratch"))
    assert np.array_equal(first[0], second[0])
    assert np.array_equal(first[1], second[1])
    assert first[2] == second[2]
    assert not np.array_equal(first[1], other[1])


def test_build_m2_manifest_and_validate(tmp_path):
    root = tmp_path / "bottle"
    (root / "train" / "good").mkdir(parents=True)
    names = []
    for index in range(3):
        name = f"{index:03d}.png"
        Image.fromarray(_normal_image(10 + index), mode="RGB").save(root / "train" / "good" / name)
        names.append(name)
    # M2 access is train/good only
    assert len(normal_image_paths(root, [f"train/good/{n}" for n in names])) == 3
    split = {
        "seed": 20260111,
        "fit": names[:2],
        "normal_val": [names[2]],
        "fit_sha256": "unused",
        "normal_val_sha256": "unused",
    }
    out_dir = tmp_path / "synthetic"
    manifest = build_manifest(root, split, out_dir, seed=20260112)
    assert manifest["counts"]["synthetic_images"] == 3
    assert manifest["counts"]["by_type"] == {name: 1 for name in DEFECT_TYPES}
    assert all(entry["source"].startswith("train/good/") for entry in manifest["entries"])
    validate_manifest(out_dir, manifest)
    mask_path = out_dir / manifest["entries"][0]["mask_path"]
    mask_path.write_bytes(mask_path.read_bytes() + b"tamper")
    with pytest.raises(Exception, match="hash"):
        validate_manifest(out_dir, manifest)


def test_geom_shapes_are_deterministic_and_valid(tmp_path):
    first_rgb, first_labels = render_geom_image(np.random.default_rng(20260113))
    second_rgb, second_labels = render_geom_image(np.random.default_rng(20260113))
    assert np.array_equal(first_rgb, second_rgb)
    assert np.array_equal(first_labels, second_labels)
    assert first_rgb.shape == (512, 512, 3)
    assert first_labels.dtype == np.uint16
    unique = np.unique(first_labels)
    assert 0 in unique and len(unique) >= 4
    out_dir = tmp_path / "geom"
    manifest = build_dataset(out_dir, tmp_path / "geom_manifest.json", seed=20260113, n_images=2)
    assert manifest["counts"] == {"images": 2, "labels": 2}
    validate_dataset(out_dir, manifest)
    with Image.open(out_dir / "labels" / "img_000.png") as handle:
        reloaded = np.asarray(handle)
    assert reloaded.shape == (512, 512)
    assert len(np.unique(reloaded)) == len(np.unique(first_labels))


def test_m2_split_is_distinct_from_m1_and_stored():
    names = [f"{index:03d}.png" for index in range(209)]
    fit_m2, val_m2 = split_names(names, seed=20260111)
    _, val_m1 = split_names(names, seed=20260110)
    assert (len(fit_m2), len(val_m2)) == (167, 42)
    assert val_m1 != val_m2
    path = "data/manifests/mvtec-bottle-m2-v1-split.json"
    stored = json.loads(open(path).read())
    assert stored["seed"] == 20260111
    assert stored["normal_val"] == val_m2
    assert stored["fit"] == fit_m2


def test_m2_defect_manifest_is_versioned_and_points_to_normal_sources():
    manifest = json.loads(open("data/manifests/mvtec-bottle-m2-v1.sha256.json").read())
    assert manifest["seed"] == 20260112
    assert manifest["counts"]["synthetic_images"] == 126
    assert manifest["counts"]["by_type"] == {name: 42 for name in DEFECT_TYPES}
    assert all(entry["source"].startswith("train/good/") for entry in manifest["entries"])
    assert all("mask_sha256" in entry for entry in manifest["entries"])
    geom = json.loads(open("data/manifests/synth-seg-geom-v1.sha256.json").read())
    assert geom["seed"] == 20260113
    assert geom["counts"]["images"] == 100


def test_m2_code_never_references_m1_test_or_masks():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    forbidden = ("test/good", "test/broken", "ground_truth/", "m1_freeze", "sealed_eval")
    targets = [root / "src" / "seg", root / "src" / "data" / "synthetic", root / "src" / "evaluation" / "m2_metrics.py"]
    for target in targets:
        paths = [target] if target.is_file() else sorted(target.rglob("*.py"))
        for path in paths:
            text = path.read_text()
            for token in forbidden:
                assert token not in text, f"forbidden M1 test reference {token!r} in {path}"


def test_m2_split_is_disjoint_and_fit_only_uses_train_good():
    split = json.loads(open("data/manifests/mvtec-bottle-m2-v1-split.json").read())
    assert set(split["fit"]).isdisjoint(split["normal_val"])
    manifest = json.loads(open("data/manifests/mvtec-bottle-m2-v1.sha256.json").read())
    assert manifest["split_seed"] == split["seed"] == 20260111
    assert {entry["source"] for entry in manifest["entries"]} <= {f"train/good/{name}" for name in split["normal_val"]}
