# Khula Darwaza — Part 1

Animated Hindi horror short (10m 07.6s, 1920×1080 @ 30 fps) rendered entirely in code:
Cairo/Pycairo puppets on painted sets, procedural sound design, and a burned-in
Roman-Hinglish caption track.

Three looks ship: **Style B** lineless flat-vector (default), **Style A** cutout-ink, and
**Shadow-Noir** (`KHULA_STYLE=noir`) — a dark 2.5D layered look with amber rim-light and
its own subtitle strip. See `docs/shadow-noir-style.md`.

**Art style: Style B — lineless flat-vector** (`पाँचवीं रोटी` look). Set `KHULA_STYLE=A`
to render the original Style A cutout-ink version instead. Captions are intentionally
*not* switched by this flag: they stay in the original Liberation Serif yellow/white/red
`cutout_ink` style in both modes.

## What is in this repository

| Path | Purpose |
| --- | --- |
| `khula-darwaza-kaggle-t4x2.ipynb` | Kaggle notebook: environment setup, RAQM/HarfBuzz probe, NVENC dual-T4 render, and scene-by-scene visual QC. |
| `khula-darwaza/` | The film: eight chapter storyboards (`film/ch1.py`–`ch8.py`), director, sets, inserts, captions, sound design, timing and lip-sync data, and the voiceover. |
| `manish-the-tech-horror-studio/scripts/horror_engine.py` | The character rig and drawing engine (articulated walk/run IK, five-finger gestures, six-viseme mouths, expressive faces). |
| `khula-darwaza/pack_kaggle_dataset.py` | Builds `dataset.zip` — the uploadable Kaggle dataset (film + engine + fonts + offline wheels). |
| `dataset.zip` | The packaged Kaggle dataset, ready to attach to the notebook. |
| `khula-darwaza-preview/khula-darwaza-part1-styleB-960p.mp4` | 960×540 preview of the full Style B (lineless) render. |
| `khula-darwaza-preview/khula-darwaza-part1-960p.mp4` | 960×540 preview of the original Style A (cutout-ink) render, for comparison. |

## Render locally

```bash
python khula-darwaza/film/render.py probe          # ffmpeg/encoder/RAQM/caption check
python khula-darwaza/film/render.py test 61 64 x    # a short clip from video time 61s–64s
python khula-darwaza/film/render.py all             # mix + all 8 parts + -14 LUFS master
```

| Env var | Default | Effect |
| --- | --- | --- |
| `KHULA_STYLE` | `B` | `B` = lineless flat-vector, `A` = cutout ink, `noir` = Shadow-Noir 2.5D |
| `KHULA_CAPTIONS` | `1` | Burned-in Roman-Hinglish captions on/off |

Captions are on by default (`KHULA_CAPTIONS=0` disables them). Digits stay ASCII `0–9`
while the on-screen cards and notes use HarfBuzz-shaped Devanagari, which requires
Pillow built with RAQM plus FriBidi/HarfBuzz at runtime.

## Render on Kaggle (GPU T4 x2)

1. Upload `dataset.zip` as a Kaggle Dataset.
2. Import `khula-darwaza-kaggle-t4x2.ipynb` into a new notebook, set the accelerator to
   **GPU T4 x2**, and attach the dataset.
3. Run all cells. Cell 3 renders the film with both T4 NVENC encoders and prints GPU
   telemetry; cell 4 verifies streams and loudness, writes labeled acting-QC contact
   sheets, and prints the download link for `khula-darwaza-part1.mp4`.

## Visual QC

The QC pass samples nearly a thousand timeline points — every shot's entry, developed
pose and exit, alternate-reverse cuts, timed knock/pulse/shake/flash/voice cues, actor
acting keys (pose, emotion, facing, posture, gaze, tremble, visibility), the start,
middle and end of every on-screen line, vehicle motion keys, the full release/fall/impact
arc of dropping props, and every chapter-card caption tail. Results are grouped into
labeled contact sheets (`scene_qc/scene_qc_NN.jpg`) for frame-by-frame review.
