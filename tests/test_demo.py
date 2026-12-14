import numpy as np
import pytest

from demo.detect import decide, render_overlay


def test_decision_ties_are_anomalous():
    assert decide(0.5, 0.5)["anomalous"] is True
    assert decide(0.4999, 0.5)["anomalous"] is False


def test_decision_reports_ratio_to_threshold():
    decision = decide(1.0, 0.25)
    assert decision["ratio"] == pytest.approx(4.0)


def test_overlay_has_three_panels_at_map_resolution():
    rng = np.random.default_rng(0)
    base = rng.integers(0, 255, (40, 30, 3), dtype=np.uint8)
    score_map = rng.random((20, 20)).astype(np.float32)
    overlay = render_overlay(base, score_map, 0.5)
    assert overlay.shape == (20, 60, 3)
    assert overlay.dtype == np.uint8


def test_overlay_mask_panel_matches_threshold():
    score_map = np.zeros((4, 4), dtype=np.float32)
    score_map[0, 0] = 1.0
    base = np.zeros((4, 4, 3), dtype=np.uint8)
    overlay = render_overlay(base, score_map, 0.5)
    mask_panel = overlay[:, 8:, 0]
    assert mask_panel[0, 0] == 255
    assert mask_panel[3, 3] == 0
