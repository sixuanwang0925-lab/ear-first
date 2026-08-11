"""Audio decoding and validation helpers."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import librosa
import numpy as np


SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac"}


def normalized_suffix(filename: str) -> str:
    """Return a supported lowercase suffix or raise a helpful error."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported audio type. Please use: {allowed}")
    return suffix


def decode_audio_bytes(data: bytes, filename: str) -> tuple[np.ndarray, int]:
    """Decode uploaded bytes to a finite mono floating-point waveform.

    A named temporary file preserves the extension so ffmpeg-backed formats such
    as M4A can be decoded. The temporary file is deleted immediately after load.
    """
    if not data:
        raise ValueError("The uploaded audio file is empty.")

    suffix = normalized_suffix(filename)
    temp_path = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
            handle.write(data)
            temp_path = handle.name
        waveform, sample_rate = librosa.load(temp_path, sr=None, mono=True)
    except Exception as exc:  # librosa exposes several backend-specific errors
        raise ValueError(
            "The audio could not be decoded. For MP3/M4A files, make sure "
            "ffmpeg is installed."
        ) from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)

    waveform = np.asarray(waveform, dtype=np.float32)
    waveform = np.nan_to_num(waveform, nan=0.0, posinf=0.0, neginf=0.0)
    if waveform.size == 0 or sample_rate <= 0:
        raise ValueError("The decoded audio has no usable samples.")
    return waveform, int(sample_rate)


def audio_metadata(waveform: np.ndarray, sample_rate: int) -> dict[str, float | int]:
    """Return basic metadata for a decoded waveform."""
    if sample_rate <= 0:
        raise ValueError("Sample rate must be positive.")
    samples = int(np.asarray(waveform).size)
    return {
        "duration": samples / float(sample_rate),
        "sample_rate": int(sample_rate),
        "samples": samples,
    }


def slice_audio(
    waveform: np.ndarray,
    sample_rate: int,
    start_seconds: float,
    end_seconds: float,
) -> np.ndarray:
    """Return a validated time slice from an audio waveform."""
    if sample_rate <= 0:
        raise ValueError("Sample rate must be positive.")
    duration = len(waveform) / float(sample_rate)
    start = max(0.0, min(float(start_seconds), duration))
    end = max(start, min(float(end_seconds), duration))
    if end - start < 0.25:
        raise ValueError("Choose an analysis range of at least 0.25 seconds.")
    first = int(round(start * sample_rate))
    last = int(round(end * sample_rate))
    return np.asarray(waveform[first:last], dtype=np.float32)
