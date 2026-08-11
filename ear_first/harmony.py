"""Explainable key/mode and chord-template analysis."""

from __future__ import annotations

from dataclasses import dataclass

import librosa
import numpy as np


PITCH_CLASSES = ("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")

# Krumhansl-Schmuckler probe-tone profiles in C, rotated for other tonics.
MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

CHORD_TEMPLATES = {
    "major": (0, 4, 7),
    "minor": (0, 3, 7),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "dim": (0, 3, 6),
    "5": (0, 7),
}


@dataclass(frozen=True)
class Candidate:
    name: str
    score: float
    confidence: float


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denominator = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denominator) if denominator else 0.0


def _relative_confidences(scores: np.ndarray, temperature: float = 8.0) -> np.ndarray:
    values = np.asarray(scores, dtype=float)
    shifted = (values - np.max(values)) * temperature
    weights = np.exp(np.clip(shifted, -60.0, 0.0))
    total = float(weights.sum())
    return weights / total if total else np.full(values.shape, 1.0 / len(values))


def rank_keys(chroma: np.ndarray, top_n: int = 3) -> list[Candidate]:
    """Rank 24 major/minor candidates from a pitch-class energy vector."""
    vector = np.asarray(chroma, dtype=float).reshape(12)
    vector = np.maximum(vector, 0.0)
    if not np.any(vector):
        return []

    names: list[str] = []
    scores: list[float] = []
    for root, pitch_name in enumerate(PITCH_CLASSES):
        for mode, base_profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
            names.append(f"{pitch_name} {mode}")
            scores.append(_cosine(vector, np.roll(base_profile, root)))
    confidences = _relative_confidences(np.asarray(scores))
    order = np.argsort(scores)[::-1][:top_n]
    return [
        Candidate(names[index], float(scores[index]), float(confidences[index]))
        for index in order
    ]


def relative_key(name: str) -> str:
    """Return the relative major/minor name for a normalized candidate label."""
    tonic, mode = name.rsplit(" ", 1)
    root = PITCH_CLASSES.index(tonic)
    if mode == "major":
        return f"{PITCH_CLASSES[(root + 9) % 12]} minor"
    if mode == "minor":
        return f"{PITCH_CLASSES[(root + 3) % 12]} major"
    raise ValueError(f"Unknown mode: {mode}")


def strong_pitch_classes(chroma: np.ndarray, count: int = 5) -> list[str]:
    vector = np.asarray(chroma, dtype=float).reshape(12)
    order = np.argsort(vector)[::-1][:count]
    return [PITCH_CLASSES[index] for index in order if vector[index] > 0]


def _chord_name(root: int, quality: str) -> str:
    suffix = {"major": "", "minor": "m", "dim": "dim"}.get(quality, quality)
    return f"{PITCH_CLASSES[root]}{suffix}"


def rank_chords(chroma: np.ndarray, top_n: int = 2) -> list[Candidate]:
    """Rank chord templates while allowing enharmonic/sus ambiguity."""
    vector = np.maximum(np.asarray(chroma, dtype=float).reshape(12), 0.0)
    total = float(vector.sum())
    if total <= 0:
        return []
    vector = vector / total

    names: list[str] = []
    scores: list[float] = []
    for root in range(12):
        for quality, intervals in CHORD_TEMPLATES.items():
            template = np.zeros(12, dtype=float)
            notes = [(root + interval) % 12 for interval in intervals]
            template[notes] = 1.0
            in_chord = float(vector[notes].sum())
            similarity = _cosine(vector, template)
            root_bonus = float(vector[root]) * 0.08
            complexity_penalty = 0.015 if quality == "5" else 0.0
            scores.append(0.65 * in_chord + 0.35 * similarity + root_bonus - complexity_penalty)
            names.append(_chord_name(root, quality))

    score_array = np.asarray(scores)
    order = np.argsort(score_array)[::-1][:top_n]
    shown_scores = score_array[order]
    shown_confidence = _relative_confidences(shown_scores, temperature=12.0)
    return [
        Candidate(names[index], float(score_array[index]), float(shown_confidence[position]))
        for position, index in enumerate(order)
    ]


def compute_chroma(waveform: np.ndarray, sample_rate: int) -> tuple[np.ndarray, np.ndarray]:
    """Compute a CQT chromagram, falling back to STFT chroma for very short clips."""
    y = np.asarray(waveform, dtype=float)
    hop_length = 512
    try:
        chroma = librosa.feature.chroma_cqt(y=y, sr=sample_rate, hop_length=hop_length)
    except Exception:
        chroma = librosa.feature.chroma_stft(y=y, sr=sample_rate, hop_length=hop_length)
    times = librosa.frames_to_time(np.arange(chroma.shape[1]), sr=sample_rate, hop_length=hop_length)
    return np.asarray(chroma, dtype=float), np.asarray(times, dtype=float)


def chord_timeline(
    chromagram: np.ndarray,
    frame_times: np.ndarray,
    beat_times: np.ndarray,
    duration: float,
    beats_per_window: int = 2,
) -> list[dict[str, object]]:
    """Rank two chord interpretations per beat-aligned time window."""
    beats = np.asarray(beat_times, dtype=float)
    if beats.size >= 2:
        boundaries = list(beats[::beats_per_window])
        if not boundaries or boundaries[0] > 0.05:
            boundaries.insert(0, 0.0)
        if boundaries[-1] < duration:
            boundaries.append(duration)
    else:
        window = 2.0
        boundaries = list(np.arange(0.0, duration, window)) + [duration]

    raw: list[dict[str, object]] = []
    for start, end in zip(boundaries[:-1], boundaries[1:]):
        if end - start < 0.1:
            continue
        mask = (frame_times >= start) & (frame_times < end)
        if not np.any(mask):
            continue
        average = np.mean(chromagram[:, mask], axis=1)
        candidates = rank_chords(average, top_n=2)
        if not candidates:
            continue
        raw.append(
            {
                "start": float(start),
                "end": float(end),
                "primary": candidates[0],
                "alternative": candidates[1] if len(candidates) > 1 else None,
                "pitch_classes": strong_pitch_classes(average, 4),
            }
        )

    # Merge adjacent windows only when both interpretations agree.
    merged: list[dict[str, object]] = []
    for item in raw:
        if (
            merged
            and merged[-1]["primary"].name == item["primary"].name
            and getattr(merged[-1]["alternative"], "name", None)
            == getattr(item["alternative"], "name", None)
        ):
            merged[-1]["end"] = item["end"]
        else:
            merged.append(dict(item))
    return merged


def analyze_harmony(
    waveform: np.ndarray,
    sample_rate: int,
    beat_times: np.ndarray,
    beats_per_window: int = 2,
) -> dict[str, object]:
    """Run key ranking and beat-aligned chord-template analysis."""
    chromagram, frame_times = compute_chroma(waveform, sample_rate)
    average = np.mean(chromagram, axis=1)
    duration = len(waveform) / float(sample_rate)
    return {
        "chromagram": chromagram,
        "frame_times": frame_times,
        "average_chroma": average,
        "key_candidates": rank_keys(average, top_n=3),
        "strong_pitch_classes": strong_pitch_classes(average, count=5),
        "chord_timeline": chord_timeline(
            chromagram,
            frame_times,
            beat_times,
            duration,
            beats_per_window,
        ),
    }
