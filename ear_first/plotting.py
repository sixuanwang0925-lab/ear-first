"""Plotly figures used by the Streamlit interface."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from .harmony import PITCH_CLASSES


def waveform_figure(
    waveform: np.ndarray,
    sample_rate: int,
    beat_times: np.ndarray,
    onset_times: np.ndarray,
) -> go.Figure:
    y = np.asarray(waveform)
    stride = max(1, len(y) // 12_000)
    samples = y[::stride]
    times = np.arange(0, len(y), stride)[: len(samples)] / float(sample_rate)
    figure = go.Figure(go.Scattergl(x=times, y=samples, mode="lines", line={"width": 1, "color": "#6C63FF"}))
    for position in np.asarray(beat_times)[:400]:
        figure.add_vline(x=float(position), line_width=1, line_color="rgba(40, 180, 150, .42)")
    for position in np.asarray(onset_times)[:600]:
        figure.add_vline(x=float(position), line_width=1, line_dash="dot", line_color="rgba(255, 120, 80, .32)")
    figure.update_layout(
        height=300,
        margin={"l": 20, "r": 20, "t": 35, "b": 20},
        xaxis_title="Time (seconds)",
        yaxis_title="Amplitude",
        title="Waveform · green = beats · orange = onsets",
        showlegend=False,
    )
    return figure


def chroma_figure(chromagram: np.ndarray, frame_times: np.ndarray) -> go.Figure:
    figure = go.Figure(
        go.Heatmap(
            z=np.asarray(chromagram),
            x=np.asarray(frame_times),
            y=list(PITCH_CLASSES),
            colorscale="Magma",
            colorbar={"title": "Energy"},
        )
    )
    figure.update_layout(
        height=380,
        margin={"l": 25, "r": 25, "t": 35, "b": 25},
        xaxis_title="Time (seconds)",
        yaxis_title="Pitch class",
        title="Chromagram",
    )
    return figure
