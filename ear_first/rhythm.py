"""Tempo, beat, onset, and beat-grid analysis."""

from __future__ import annotations

import librosa
import numpy as np


def _as_float(value: object) -> float:
    array = np.asarray(value, dtype=float).reshape(-1)
    return float(array[0]) if array.size else 0.0


def interval_consistency(beat_times: np.ndarray) -> float:
    """Return a 0..1 heuristic measuring stability of detected beat intervals."""
    intervals = np.diff(np.asarray(beat_times, dtype=float))
    intervals = intervals[intervals > 0]
    if intervals.size < 2:
        return 0.0
    coefficient_of_variation = float(np.std(intervals) / np.mean(intervals))
    return float(np.clip(1.0 - coefficient_of_variation, 0.0, 1.0))


def quantize_onsets(
    onset_times: np.ndarray,
    beat_times: np.ndarray,
    subdivisions_per_beat: int = 4,
) -> list[dict[str, float | int]]:
    """Map onsets to the nearest beat subdivision without changing the audio."""
    if subdivisions_per_beat not in {2, 4}:
        raise ValueError("subdivisions_per_beat must be 2 (1/8) or 4 (1/16).")

    beats = np.asarray(beat_times, dtype=float)
    onsets = np.asarray(onset_times, dtype=float)
    if beats.size < 2:
        return []
    beat_interval = float(np.median(np.diff(beats)))
    if beat_interval <= 0:
        return []
    step = beat_interval / subdivisions_per_beat
    first_beat = float(beats[0])

    mapped: list[dict[str, float | int]] = []
    for onset in onsets:
        grid_index = int(round((float(onset) - first_beat) / step))
        if grid_index < 0:
            continue
        grid_time = first_beat + grid_index * step
        mapped.append(
            {
                "onset_time": float(onset),
                "grid_time": grid_time,
                "grid_index": grid_index,
                "beat_index": grid_index // subdivisions_per_beat,
                "subdivision": grid_index % subdivisions_per_beat,
                "deviation_ms": (float(onset) - grid_time) * 1000.0,
            }
        )
    return mapped


def onset_pattern_rows(
    quantized: list[dict[str, float | int]],
    time_signature: int = 4,
    subdivisions_per_beat: int = 4,
    max_bars: int = 8,
) -> list[dict[str, str | int]]:
    """Build compact bar-level dot patterns for the Streamlit table."""
    if time_signature <= 0:
        raise ValueError("time_signature must be positive.")
    cells_per_bar = time_signature * subdivisions_per_beat
    if not quantized:
        return []
    largest = max(int(item["grid_index"]) for item in quantized)
    bars = min(max_bars, largest // cells_per_bar + 1)
    occupied = {int(item["grid_index"]) for item in quantized}
    rows: list[dict[str, str | int]] = []
    for bar in range(bars):
        start = bar * cells_per_bar
        cells = ["●" if start + index in occupied else "·" for index in range(cells_per_bar)]
        rows.append({"Bar": bar + 1, "Onset pattern": "  ".join(cells)})
    return rows


def analyze_rhythm(
    waveform: np.ndarray,
    sample_rate: int,
    subdivisions_per_beat: int = 4,
) -> dict[str, object]:
    """Estimate tempo, beat locations, onsets, and quantized onset positions."""
    y = np.asarray(waveform, dtype=float)
    if y.size < max(32, int(sample_rate * 0.25)):
        raise ValueError("The selected range is too short for rhythm analysis.")

    hop_length = 512
    onset_envelope = librosa.onset.onset_strength(y=y, sr=sample_rate, hop_length=hop_length)
    tempo, beat_frames = librosa.beat.beat_track(
        onset_envelope=onset_envelope,
        sr=sample_rate,
        hop_length=hop_length,
        units="frames",
    )
    onset_frames = librosa.onset.onset_detect(
        onset_envelope=onset_envelope,
        sr=sample_rate,
        hop_length=hop_length,
        units="frames",
        backtrack=False,
    )
    beat_times = librosa.frames_to_time(beat_frames, sr=sample_rate, hop_length=hop_length)
    onset_times = librosa.frames_to_time(onset_frames, sr=sample_rate, hop_length=hop_length)
    quantized = quantize_onsets(onset_times, beat_times, subdivisions_per_beat)
    return {
        "tempo": _as_float(tempo),
        "beat_times": np.asarray(beat_times, dtype=float),
        "onset_times": np.asarray(onset_times, dtype=float),
        "onset_envelope": np.asarray(onset_envelope, dtype=float),
        "interval_consistency": interval_consistency(beat_times),
        "quantized_onsets": quantized,
    }
