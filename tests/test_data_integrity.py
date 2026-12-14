import pytest
from PIL import Image

from data.manifest import DatasetError, scan_dataset

from conftest import DEFECTS, FIXTURE_EXPECTED


def test_scan_counts(bottle_tree):
    layout = scan_dataset(bottle_tree, FIXTURE_EXPECTED)
    assert layout.counts == {"train_good": 10, "test_good": 3, "test_defect": 5}
    assert sorted(layout.defects) == sorted(DEFECTS)


def test_wrong_count_rejected(bottle_tree):
    expected = {**FIXTURE_EXPECTED, "test_good": 99}
    with pytest.raises(DatasetError, match="test_good"):
        scan_dataset(bottle_tree, expected)


def test_missing_mask_rejected(bottle_tree):
    (bottle_tree / "ground_truth" / "broken_large" / "000_mask.png").unlink()
    with pytest.raises(DatasetError, match="masks missing"):
        scan_dataset(bottle_tree, FIXTURE_EXPECTED)


def test_extra_mask_rejected(bottle_tree):
    Image.new("L", (32, 32), 255).save(bottle_tree / "ground_truth" / "broken_large" / "999_mask.png")
    with pytest.raises(DatasetError, match="masks without image"):
        scan_dataset(bottle_tree, FIXTURE_EXPECTED)


def test_corrupt_image_rejected(bottle_tree):
    (bottle_tree / "train" / "good" / "000.png").write_bytes(b"not a png")
    with pytest.raises(DatasetError, match="unreadable image"):
        scan_dataset(bottle_tree, FIXTURE_EXPECTED)


def test_inconsistent_size_rejected(bottle_tree):
    Image.new("RGB", (16, 16), (0, 0, 0)).save(bottle_tree / "train" / "good" / "009.png")
    with pytest.raises(DatasetError, match="inconsistent image sizes"):
        scan_dataset(bottle_tree, FIXTURE_EXPECTED)


def test_mask_size_mismatch_rejected(bottle_tree):
    Image.new("L", (16, 16), 255).save(bottle_tree / "ground_truth" / "contamination" / "000_mask.png")
    with pytest.raises(DatasetError, match="expected"):
        scan_dataset(bottle_tree, FIXTURE_EXPECTED)


def test_missing_dataset_rejected(tmp_path):
    with pytest.raises(DatasetError, match="train/good"):
        scan_dataset(tmp_path / "nowhere")
