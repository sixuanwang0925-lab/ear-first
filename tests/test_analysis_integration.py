import librosa
import numpy as np

from ear_first.harmony import analyze_harmony
from ear_first.rhythm import analyze_rhythm


def test_synthetic_120_bpm_click_track_is_detected():
    sample_rate = 22_050
    duration = 8.0
    waveform = librosa.clicks(
        times=np.arange(0.0, duration, 0.5),
        sr=sample_rate,
        length=int(duration * sample_rate),
    )
    result = analyze_rhythm(waveform, sample_rate, subdivisions_per_beat=4)
    assert 115.0 <= result["tempo"] <= 125.0
    assert len(result["beat_times"]) >= 12
    assert len(result["onset_times"]) >= 12


def test_synthetic_b_minor_material_includes_b_minor_and_d_major():
    sample_rate = 22_050
    time = np.arange(6 * sample_rate) / sample_rate
    frequencies = [123.47, 146.83, 185.00, 246.94, 293.66, 369.99]
    amplitudes = [1.0, 0.55, 0.72, 0.8, 0.45, 0.35]
    waveform = sum(
        amplitude * np.sin(2 * np.pi * frequency * time)
        for amplitude, frequency in zip(amplitudes, frequencies)
    ).astype(np.float32)
    result = analyze_harmony(
        waveform,
        sample_rate,
        beat_times=np.arange(0.0, 6.0, 0.5),
        beats_per_window=2,
    )
    names = [candidate.name for candidate in result["key_candidates"]]
    assert names[0] == "B minor"
    assert "D major" in names
