import json

import pytest

from data.manifest import (
    DatasetError,
    ManifestError,
    build_manifest,
    validate_manifest,
    write_manifest,
)

from conftest import FIXTURE_EXPECTED


def _build(root):
    return build_manifest(
        root,
        dataset_id="fixture-bottle",
        version="1.0",
        license="CC-BY-NC-SA-4.0",
        seed=20260110,
        expected=FIXTURE_EXPECTED,
    )


def test_manifest_content(bottle_tree):
    manifest = _build(bottle_tree)
    assert manifest["counts"] == {"train_good": 10, "test_good": 3, "test_defect": 5}
    assert manifest["splits"]["fit"]["count"] == 8
    assert manifest["splits"]["normal_val"]["count"] == 2
    paths = {entry["path"] for entry in manifest["files"]}
    assert "train/good/000.png" in paths
    assert "ground_truth/broken_large/000_mask.png" in paths
    assert len(paths) == 10 + 3 + 5 + 5


def test_manifest_is_reproducible(bottle_tree):
    first = _build(bottle_tree)
    second = _build(bottle_tree)
    first.pop("created_utc")
    second.pop("created_utc")
    assert first == second


def test_validate_accepts_untouched_dataset(bottle_tree):
    validate_manifest(bottle_tree, _build(bottle_tree))


def test_validate_detects_tampering(bottle_tree):
    manifest = _build(bottle_tree)
    target = bottle_tree / "train" / "good" / "000.png"
    target.write_bytes(target.read_bytes() + b"\x00")
    with pytest.raises(ManifestError, match="hash mismatch"):
        validate_manifest(bottle_tree, manifest)


def test_validate_detects_missing_file(bottle_tree):
    manifest = _build(bottle_tree)
    (bottle_tree / "test" / "good" / "000.png").unlink()
    with pytest.raises(ManifestError, match="missing file"):
        validate_manifest(bottle_tree, manifest)


def test_licence_is_mandatory(bottle_tree):
    with pytest.raises(DatasetError, match="licence"):
        build_manifest(
            bottle_tree,
            dataset_id="fixture-bottle",
            version="1.0",
            license="",
            seed=20260110,
            expected=FIXTURE_EXPECTED,
        )


def test_write_manifest_roundtrip(bottle_tree, tmp_path):
    manifest = _build(bottle_tree)
    out = tmp_path / "m.json"
    write_manifest(manifest, out)
    assert json.loads(out.read_text())["dataset_id"] == "fixture-bottle"
