import numpy as np
import pytest

from ear_first.harmony import (
    MAJOR_PROFILE,
    MINOR_PROFILE,
    PITCH_CLASSES,
    chord_timeline,
    rank_chords,
    rank_keys,
    relative_key,
    strong_pitch_classes,
)


def test_c_major_profile_ranks_c_major_first():
    assert rank_keys(MAJOR_PROFILE)[0].name == "C major"


def test_a_minor_profile_rotation_ranks_a_minor_first():
    assert rank_keys(np.roll(MINOR_PROFILE, 9))[0].name == "A minor"


def test_zero_chroma_has_no_key_candidate():
    assert rank_keys(np.zeros(12)) == []


def test_relative_major_and_minor():
    assert relative_key("C major") == "A minor"
    assert relative_key("B minor") == "D major"


def test_relative_key_rejects_unknown_mode():
    with pytest.raises(ValueError, match="Unknown mode"):
        relative_key("C dorian")


def test_c_major_triad_ranks_c_major_chord_first():
    chroma = np.zeros(12)
    chroma[[0, 4, 7]] = 1.0
    assert rank_chords(chroma)[0].name == "C"


def test_sus_pitch_collection_keeps_two_interpretations():
    chroma = np.zeros(12)
    chroma[[0, 2, 7]] = 1.0
    names = {candidate.name for candidate in rank_chords(chroma, top_n=2)}
    assert names == {"Csus2", "Gsus4"}


def test_strong_pitch_classes_are_energy_ordered():
    chroma = np.zeros(12)
    chroma[[11, 2, 6]] = [3, 2, 1]
    assert strong_pitch_classes(chroma, 3) == ["B", "D", "F♯"]


def test_chord_timeline_uses_fixed_windows_without_beats():
    chromagram = np.zeros((12, 8))
    chromagram[[0, 4, 7], :] = 1.0
    times = np.arange(8) * 0.5
    timeline = chord_timeline(chromagram, times, np.array([]), duration=4.0)
    assert len(timeline) == 1
    assert timeline[0]["primary"].name == "C"
    assert timeline[0]["start"] == 0.0
    assert timeline[0]["end"] == 4.0
