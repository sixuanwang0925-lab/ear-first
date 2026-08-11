import numpy as np
import pytest

from ear_first.audio_io import audio_metadata, normalized_suffix, slice_audio


def test_normalized_suffix_accepts_supported_uppercase_extension():
    assert normalized_suffix("demo.WAV") == ".wav"


def test_normalized_suffix_rejects_unknown_extension():
    with pytest.raises(ValueError, match="Unsupported"):
        normalized_suffix("demo.aac")


def test_audio_metadata_reports_duration_and_rate():
    metadata = audio_metadata(np.zeros(44_100), 44_100)
    assert metadata == {"duration": 1.0, "sample_rate": 44_100, "samples": 44_100}


def test_slice_audio_uses_requested_range():
    waveform = np.arange(1_000, dtype=np.float32)
    selected = slice_audio(waveform, 1_000, 0.25, 0.75)
    assert len(selected) == 500
    assert selected[0] == 250


def test_slice_audio_rejects_too_short_range():
    with pytest.raises(ValueError, match="at least 0.25"):
        slice_audio(np.zeros(1_000), 1_000, 0.1, 0.2)
