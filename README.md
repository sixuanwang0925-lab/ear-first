# Ear First / 先听 🎧

**Listen. Guess. Verify. · 先相信耳朵，再让机器验证。**

Ear First is an open-source ear-training and music-analysis tool for people who
are learning to transcribe songs, arrange music, or understand what they hear.
Upload a full mix or any combination of stems, write down your own listening
guess, and then use transparent audio features to verify it.

Ear First 是一个面向扒歌、编曲和音乐分析学习者的开源工具。你可以上传整体音轨，
也可以只上传吉他、贝斯、鼓、键盘、人声或其他任意一轨。先写下自己的听觉判断，
再揭晓算法分析。

> The machine is a second pair of ears, not the judge. 机器不是裁判，是第二双耳朵。

## Current features / 当前功能

- Optional track slots: Full Mix, Guitar, Bass, Drums, Keyboard, Vocal, Other
- WAV, MP3, M4A, and FLAC upload and playback
- Selectable analysis range
- Listen First guess-and-reveal workflow
- BPM, beat positions, onset detection, and 1/8 or 1/16 quantization
- Waveform with beat/onset markers
- Top three major/minor tonal-center candidates
- Relative major/minor explanation, pitch-class summary, and chromagram
- Beat-aligned chord timeline with two candidates and visible ambiguity

Your written guess **never enters the analysis algorithms**. It only unlocks
the Reveal button and creates a side-by-side learning comparison.

## Quick start / 本地运行

Requirements: Python 3.10 or newer. MP3/M4A decoding also requires `ffmpeg`.

On macOS:

```bash
brew install ffmpeg

git clone https://github.com/sixuanwang0925-lab/ear-first.git
cd ear-first

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

streamlit run app.py
```

Open the local address printed by Streamlit, usually
<http://localhost:8501>.

## How to use / 使用方法

1. Upload any one track or several optional tracks.
2. Choose which uploaded track to analyze and select a time range.
3. Write what you hear and click **Save My Guess**.
4. Choose a rhythm grid and chord window.
5. Click **Reveal Analysis**.
6. Compare your ear with the rhythm, tonal-center, and chord evidence.

Drum-only audio may not contain enough pitched material for useful key/chord
analysis. Bass-only audio can suggest a tonal center but usually cannot define
the complete harmony. These are musical limitations, not upload errors.

## What confidence means / 置信度说明

Values labeled **Relative confidence** compare the candidates produced by the
same algorithm. They are not statistical probabilities and do not prove a
single correct musical interpretation. Relative major/minor keys and sus-chord
spellings can share the same pitch collection, so Ear First intentionally keeps
alternatives visible.

See [docs/ALGORITHMS.md](docs/ALGORITHMS.md) for implementation details.

## Privacy and copyright / 隐私与版权

- Uploaded audio is decoded for the current app session; the project does not
  contain a song library or download feature.
- Do not commit commercial recordings, user uploads, or stems to this repo.
- Only upload audio you have the right to use, or audio used lawfully for
  personal study.
- Never commit `.streamlit/secrets.toml`, API keys, passwords, or tokens.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Bug reports and small, focused pull requests are welcome. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## Roadmap

Planned work includes bass dominant-note analysis, vocal pitch contours,
manual section comparison, improved chord smoothing, and optional local stem
separation. Genre labeling, automatic full transcription, cloud accounts, and
song downloading are intentionally outside the current scope.

See [docs/ROADMAP.md](docs/ROADMAP.md).

## License

[MIT](LICENSE) © 2026 Sixuan Wang
