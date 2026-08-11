import numpy as np
import pytest

from ear_first.rhythm import interval_consistency, onset_pattern_rows, quantize_onsets


def test_interval_consistency_is_one_for_even_beats():
    assert interval_consistency(np.array([0.0, 0.5, 1.0, 1.5])) == pytest.approx(1.0)


def test_interval_consistency_drops_for_uneven_beats():
    assert interval_consistency(np.array([0.0, 0.5, 1.3, 1.5])) < 0.6


def test_interval_consistency_needs_three_beats():
    assert interval_consistency(np.array([0.0, 0.5])) == 0.0


def test_quantize_onsets_maps_to_sixteenth_grid():
    result = quantize_onsets(np.array([0.01, 0.13, 0.51]), np.array([0.0, 0.5, 1.0]), 4)
    assert [item["grid_index"] for item in result] == [0, 1, 4]
    assert result[1]["deviation_ms"] == pytest.approx(5.0)


def test_quantize_onsets_rejects_unknown_subdivision():
    with pytest.raises(ValueError, match="must be 2"):
        quantize_onsets(np.array([0.0]), np.array([0.0, 0.5]), 3)


def test_onset_pattern_rows_builds_bar_pattern():
    quantized = [{"grid_index": index} for index in (0, 4, 8, 12)]
    rows = onset_pattern_rows(quantized, time_signature=4, subdivisions_per_beat=4)
    assert len(rows) == 1
    assert rows[0]["Onset pattern"].count("●") == 4
