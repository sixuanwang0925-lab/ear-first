"""Ear First — Listen. Guess. Verify."""

from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from ear_first.audio_io import audio_metadata, decode_audio_bytes, slice_audio
from ear_first.harmony import analyze_harmony, relative_key
from ear_first.plotting import chroma_figure, waveform_figure
from ear_first.rhythm import analyze_rhythm, onset_pattern_rows


st.set_page_config(page_title="Ear First / 先听", page_icon="🎧", layout="wide")

TRACK_SLOTS = {
    "full_mix": "整体音轨 / Full Mix",
    "guitar": "吉他 / Guitar",
    "bass": "贝斯 / Bass",
    "drums": "鼓 / Drums",
    "keyboard": "键盘 / Keyboard",
    "vocal": "人声 / Vocal",
    "other": "其他 / Other",
}


@st.cache_data(show_spinner=False)
def cached_decode(data: bytes, filename: str):
    return decode_audio_bytes(data, filename)


@st.cache_data(show_spinner=False)
def cached_analysis(data: bytes, filename: str, start: float, end: float, subdivisions: int, chord_window: int):
    waveform, sample_rate = decode_audio_bytes(data, filename)
    selected = slice_audio(waveform, sample_rate, start, end)
    rhythm = analyze_rhythm(selected, sample_rate, subdivisions)
    harmony = analyze_harmony(selected, sample_rate, rhythm["beat_times"], chord_window)
    return selected, sample_rate, rhythm, harmony


def seconds_label(seconds: float) -> str:
    minutes, remainder = divmod(max(0.0, seconds), 60.0)
    return f"{int(minutes):02d}:{remainder:04.1f}"


st.title("🎧 Ear First / 先听")
st.caption("Listen. Guess. Verify. · 先相信耳朵，再让机器验证。")
st.info("每个轨道都是可选项。只上传一轨也能开始，不需要把所有分轨传齐。")

with st.expander("隐私与版权 / Privacy", expanded=False):
    st.write(
        "音频仅在当前 Streamlit 会话中解码和分析，不会写入项目仓库。"
        "请只上传你有权使用的音频；公开仓库不包含商业歌曲或用户音轨。"
    )

st.subheader("1 · 上传音频 / Upload")
uploaded: dict[str, dict[str, object]] = {}
columns = st.columns(2)
for index, (slot, label) in enumerate(TRACK_SLOTS.items()):
    with columns[index % 2]:
        file = st.file_uploader(
            label,
            type=["wav", "mp3", "m4a", "flac"],
            key=f"upload_{slot}",
            help="可选；支持 WAV、MP3、M4A、FLAC。",
        )
        if file is not None:
            data = file.getvalue()
            try:
                waveform, sample_rate = cached_decode(data, file.name)
                metadata = audio_metadata(waveform, sample_rate)
                uploaded[slot] = {
                    "label": label,
                    "name": file.name,
                    "data": data,
                    "waveform": waveform,
                    "sample_rate": sample_rate,
                    "metadata": metadata,
                }
                st.caption(
                    f"{file.name} · {seconds_label(float(metadata['duration']))} · "
                    f"{int(metadata['sample_rate']):,} Hz"
                )
                st.audio(data)
            except ValueError as exc:
                st.error(str(exc))

if not uploaded:
    st.warning("上传任意一条音轨后即可继续。")
    st.stop()

slot_keys = list(uploaded)
source_slot = st.selectbox(
    "选择本次分析的轨道 / Track to analyze",
    options=slot_keys,
    format_func=lambda key: str(uploaded[key]["label"]),
)
source = uploaded[source_slot]
duration = float(source["metadata"]["duration"])

st.subheader("2 · 选择区间 / Range")
if duration <= 0.5:
    st.error("音频太短，请上传至少 0.5 秒的音频。")
    st.stop()
start, end = st.slider(
    "分析范围（秒）",
    min_value=0.0,
    max_value=float(round(duration, 3)),
    value=(0.0, float(round(duration, 3))),
    step=max(0.01, min(0.25, duration / 200)),
)
st.caption(f"当前范围：{seconds_label(start)} – {seconds_label(end)}")

audio_id = hashlib.sha256(source["data"]).hexdigest()[:16]
guess_state_key = f"guess_{audio_id}_{start:.3f}_{end:.3f}"

st.subheader("3 · Listen First / 先听")
st.write("分析前先写下你听到的内容。这里没有评分，猜测也不会参与机器计算。")
with st.form(f"listen_first_{guess_state_key}"):
    left, right = st.columns(2)
    with left:
        guess_tempo = st.text_input("Tempo / 速度", placeholder="例如：大约 108 BPM")
        guess_tonality = st.text_input("Key / 调性", placeholder="例如：B minor，也可能是 D major")
        guess_bass = st.text_input("Bass notes / 贝斯音", placeholder="例如：B → G → F♯")
    with right:
        guess_chords = st.text_input("Chord loop / 和弦循环", placeholder="例如：Bm → G → F♯sus4")
        guess_groove = st.text_input("Groove / 身体感觉", placeholder="例如：向后拖、跛脚感、很直")
        guess_notes = st.text_area("Your notes / 其他笔记", height=100)
    save_guess = st.form_submit_button("Save My Guess / 保存我的判断", type="primary")

if save_guess:
    st.session_state[guess_state_key] = {
        "Tempo": guess_tempo,
        "Key": guess_tonality,
        "Bass": guess_bass,
        "Chords": guess_chords,
        "Groove": guess_groove,
        "Notes": guess_notes,
    }

saved_guess = st.session_state.get(guess_state_key)
if saved_guess:
    with st.expander("已保存的听觉判断 / Saved guess", expanded=False):
        st.json(saved_guess)

settings_left, settings_right = st.columns(2)
with settings_left:
    grid_label = st.radio("节奏网格", ["1/16", "1/8"], horizontal=True)
    subdivisions = 4 if grid_label == "1/16" else 2
with settings_right:
    chord_window = st.radio("和弦分析窗口", [1, 2], index=1, horizontal=True, format_func=lambda value: f"每 {value} 拍")

reveal = st.button(
    "Reveal Analysis / 揭晓分析",
    type="primary",
    disabled=saved_guess is None,
    help="请先保存自己的判断。猜测只控制揭晓按钮，不影响算法。",
)

if not reveal:
    if saved_guess is None:
        st.caption("保存听觉判断后才会开放分析。")
    st.stop()

with st.spinner("正在听这段音频…"):
    try:
        selected, sample_rate, rhythm, harmony = cached_analysis(
            source["data"],
            str(source["name"]),
            start,
            end,
            subdivisions,
            chord_window,
        )
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

st.subheader("4 · Verify / 验证")
overview_tab, rhythm_tab, harmony_tab = st.tabs(["总览 / Overview", "节奏 / Rhythm", "和声 / Harmony"])

with overview_tab:
    metric_columns = st.columns(3)
    metric_columns[0].metric("Estimated BPM", f"{float(rhythm['tempo']):.1f}" if rhythm["tempo"] else "—")
    metric_columns[1].metric("Beat consistency", f"{float(rhythm['interval_consistency']) * 100:.0f}%")
    key_candidates = harmony["key_candidates"]
    metric_columns[2].metric("Top tonal candidate", key_candidates[0].name if key_candidates else "—")
    st.caption(
        "Beat consistency 与 tonal confidence 都是算法内部的相对指标，不是统计学概率，也不等于音乐上的唯一答案。"
    )
    st.markdown("#### Your Ear ↔ Machine")
    comparison = pd.DataFrame(
        [
            {"Item": "Tempo", "Your ear": saved_guess.get("Tempo") or "—", "Machine": f"{float(rhythm['tempo']):.1f} BPM" if rhythm["tempo"] else "—"},
            {"Item": "Key", "Your ear": saved_guess.get("Key") or "—", "Machine": key_candidates[0].name if key_candidates else "—"},
            {"Item": "Chords", "Your ear": saved_guess.get("Chords") or "—", "Machine": "See chord timeline"},
        ]
    )
    st.dataframe(comparison, use_container_width=True, hide_index=True)

with rhythm_tab:
    st.plotly_chart(
        waveform_figure(selected, sample_rate, rhythm["beat_times"], rhythm["onset_times"]),
        use_container_width=True,
    )
    st.write(
        f"检测到 **{len(rhythm['beat_times'])}** 个 beats 和 **{len(rhythm['onset_times'])}** 个 onsets。"
    )
    rows = onset_pattern_rows(rhythm["quantized_onsets"], 4, subdivisions)
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        deviations = [abs(float(item["deviation_ms"])) for item in rhythm["quantized_onsets"]]
        if deviations:
            st.caption(f"到最近 {grid_label} 网格的平均绝对偏差：{sum(deviations) / len(deviations):.1f} ms")
    else:
        st.info("这段音频没有足够稳定的 beat/onset 来建立节奏网格。可尝试鼓轨或更长的区间。")

with harmony_tab:
    if not key_candidates:
        st.info("这段音频没有足够的音高信息来判断调性。")
    else:
        st.markdown("#### Tonal Center Candidates")
        key_table = []
        for index, candidate in enumerate(key_candidates, start=1):
            key_table.append(
                {
                    "Rank": index,
                    "Candidate": candidate.name,
                    "Relative confidence": f"{candidate.confidence * 100:.1f}%",
                    "Relative key": relative_key(candidate.name),
                }
            )
        st.dataframe(pd.DataFrame(key_table), use_container_width=True, hide_index=True)
        st.write("Strong pitch classes: **" + " / ".join(harmony["strong_pitch_classes"]) + "**")
        st.caption(
            "关系大小调共享相同音阶材料，因此仅靠 pitch collection 往往无法完全区分。排序来自 chroma 与调性模板的相似度。"
        )
        st.plotly_chart(chroma_figure(harmony["chromagram"], harmony["frame_times"]), use_container_width=True)

    st.markdown("#### Chord Timeline")
    timeline_rows = []
    for item in harmony["chord_timeline"]:
        primary = item["primary"]
        alternative = item["alternative"]
        timeline_rows.append(
            {
                "Time": f"{seconds_label(start + float(item['start']))} – {seconds_label(start + float(item['end']))}",
                "Candidate A": f"{primary.name} · {primary.confidence * 100:.0f}%",
                "Candidate B": f"{alternative.name} · {alternative.confidence * 100:.0f}%" if alternative else "—",
                "Detected pitch classes": " / ".join(item["pitch_classes"]),
            }
        )
    if timeline_rows:
        st.dataframe(pd.DataFrame(timeline_rows), use_container_width=True, hide_index=True)
        st.caption("两个名称可能代表相同或相近的 pitch collection；这里保留歧义，不强行给唯一答案。")
    else:
        st.info("没有形成稳定的和弦候选。请尝试更长区间，或改用整体、吉他、键盘等和声信息较丰富的轨道。")

st.divider()
st.caption("Ear First v0.1 · Machine is a second pair of ears, not the judge.")
