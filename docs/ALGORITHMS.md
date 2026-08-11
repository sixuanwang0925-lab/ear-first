# Algorithms and interpretation

Ear First favors small, explainable signal-processing methods over opaque
one-click answers. User guesses are stored only for comparison in Streamlit
session state and are never passed into any analyzer.

## Audio

`librosa.load` decodes each selected file to a mono floating-point waveform at
its native sample rate. A short-lived temporary file preserves the upload's
extension for decoder compatibility and is removed immediately after decoding.

## Tempo and rhythm

The rhythm engine uses a spectral onset-strength envelope, librosa beat
tracking, and onset detection. Each onset is mapped to the nearest 1/8 or 1/16
position based on the median detected beat interval. The displayed timing
deviation is descriptive; it is not automatically interpreted as swing,
laid-back timing, or genre.

Beat consistency is `1 - coefficient_of_variation` of the detected inter-beat
intervals, clipped to 0–1. It is a heuristic stability indicator, not a
probability that the BPM is correct.

## Tonal center

The average CQT chroma vector is compared with all 24 rotations of the
Krumhansl-Schmuckler major and minor profiles using cosine similarity. Scores
are transformed into relative display weights. Relative major/minor pairs share
pitch material, and timbre, non-tonal percussion, short excerpts, borrowed
chords, or tuning differences can change the ranking.

## Chords

Each one- or two-beat chroma window is compared with transposed templates for:

- major
- minor
- sus2
- sus4
- diminished
- power/no-third

Energy inside the template, cosine similarity, and a small root-energy bonus
form the score. Ear First shows the top two names because identical collections
can have multiple harmonic readings—for example, `Csus2` and `Gsus4` contain
the same three pitch classes. Adjacent windows with matching interpretations
are merged for readability.

## Known limitations

- No automatic time-signature detection; the rhythm display currently assumes
  4/4 presentation.
- No source separation.
- No chord inversions, seventh chords, cadence model, or learned chord model.
- No automatic section or genre detection.
- Drum stems do not provide reliable tonal evidence; monophonic bass does not
  provide complete chord evidence.

Results should be treated as evidence to inspect, not ground truth.
