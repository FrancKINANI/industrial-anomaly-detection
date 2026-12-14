from pathlib import Path

from shared.run import RunRecord


def test_per_item_union_of_columns(tmp_path):
    run = RunRecord(tmp_path, "M1", "M1-test-abc", {}, "exploratory")
    run.write_per_item(
        [
            {"path": "test/good/a.png", "score": "0.1"},
            {"path": "test/broken_large/b.png", "score": "0.9", "dice": "0.5"},
        ]
    )
    lines = (Path(run.path) / "per_item.csv").read_text().strip().splitlines()
    header = lines[0].split(",")
    assert header == ["path", "score", "dice"]
    assert lines[1].endswith(",")
