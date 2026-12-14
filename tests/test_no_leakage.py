import pytest

from data.access import LeakageError, normal_image_paths


def test_accepts_fit_images(bottle_tree):
    paths = normal_image_paths(bottle_tree, ["train/good/000.png", "train/good/001.png"])
    assert len(paths) == 2
    assert all(path.is_file() for path in paths)


@pytest.mark.parametrize(
    "relative",
    [
        "test/good/000.png",
        "test/broken_large/000.png",
        "ground_truth/broken_large/000_mask.png",
        "../bottle/train/good/000.png",
        "/etc/passwd",
        "train/good/000_mask.png",
    ],
)
def test_rejects_non_fit_paths(bottle_tree, relative):
    with pytest.raises(LeakageError):
        normal_image_paths(bottle_tree, [relative])


def test_missing_file_raises(bottle_tree):
    with pytest.raises(FileNotFoundError):
        normal_image_paths(bottle_tree, ["train/good/999.png"])
