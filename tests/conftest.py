from pathlib import Path

import pytest
from PIL import Image

DEFECTS = {"broken_large": 2, "broken_small": 2, "contamination": 1}
FIXTURE_EXPECTED = {
    "train_good": 10,
    "test_good": 3,
    "test_defect": 5,
    "defect_dirs": DEFECTS,
}


def _write_png(path: Path, size: tuple[int, int] = (32, 32), mode: str = "RGB", value: int = 128) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    color = (value, value, value) if mode == "RGB" else value
    Image.new(mode, size, color).save(path)


@pytest.fixture
def bottle_tree(tmp_path: Path) -> Path:
    root = tmp_path / "bottle"
    for index in range(10):
        _write_png(root / "train" / "good" / f"{index:03d}.png", value=40 + index)
    for index in range(3):
        _write_png(root / "test" / "good" / f"{index:03d}.png", value=200)
    for defect_type, count in DEFECTS.items():
        for index in range(count):
            name = f"{index:03d}"
            _write_png(root / "test" / defect_type / f"{name}.png", value=10 + index)
            _write_png(root / "ground_truth" / defect_type / f"{name}_mask.png", mode="L", value=255)
    return root
