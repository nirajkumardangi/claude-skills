#!/usr/bin/env python3
"""Package KHULA DARWAZA (Part 1) + engine + fonts + offline wheels into /home/user/claude-skills/dataset.zip for Kaggle."""
import os
import tempfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ZIP = os.path.join(REPO, "dataset.zip")
FONT_CANDIDATES = ["/tmp/dataset_assets/fonts", "/tmp/fonts", "/home/user/fonts"]
WHEEL_CANDIDATES = ["/tmp/dataset_assets/wheels", "/tmp/pkg_check"]

README = """# KHULA DARWAZA (Part 1) — Kaggle Dual-T4 GPU Render Dataset (v4 Multi-Look)

Attach this dataset to `khula-darwaza-kaggle-t4x2.ipynb` on Kaggle with Accelerator set to **GPU T4 x2**.

**Looks.** One film, three looks, selected by `KHULA_STYLE`:

| Value | Look |
| --- | --- |
| `B` (default) | lineless flat-vector |
| `A` | original cutout-ink |
| `noir` | Shadow-Noir: dark 2.5D layered, amber rim-light, own subtitle strip |

The notebook's `RENDER_STYLES` renders several looks in one run (default `["B", "noir"]`) into separate mp4 files. Captions stay on by default (`KHULA_CAPTIONS=1`); for `noir` the ASS caption track is skipped because that style draws its own subtitle strip.

## Contents
- `khula-darwaza/`: Eight-chapter storyboard, script-time keyframe director, continuous RMS plus six-viseme mouth channels, Hindi Devanagari text, captions, sets, inserts, audio, timing and lip-sync data, and the look modules (`style.py` for A/B, `noir.py` for Shadow-Noir).
- `manish-the-tech-horror-studio/scripts/`: Articulated 2D character rig with ground-locked walk/run foot IK, momentum-driven body/prop motion, expressive jaw/eyes, five-finger gesture/grip shapes and Dual-GPU `h264_nvenc` support.
- `fonts/`: Bundled `Noto Sans Devanagari`, `Noto Sans`, `Liberation Serif`, and `Tinos` TTF fonts for accurate Hindi shaping and matching bottom captions.
- `wheels/`: Offline Python wheels (`cairocffi`, `soundfile`, `cffi`, `pycparser`) for Python 3.10–3.13.

The Kaggle setup verifies the FFmpeg `ass` filter/libass, Pillow's `features.check('raqm')`, and the `libfribidi.so.0` runtime name before rendering.

The QC cell builds one labeled contact sheet per batch of samples: every authored shot's entry/developed pose/exit,
each alternate-reverse cut, timed knock/pulse/shake/flash/voice cues, actor acting keys (pose, emotion, facing,
posture, head/gaze, tremble, visibility), on-screen dialogue line start/mid/end for lip-sync, vehicle motion keys,
the full release/fall/impact arc of dropping props, and every chapter-card caption tail.
"""


def _first_existing_dir(paths):
    for p in paths:
        if p and os.path.isdir(p) and os.listdir(p):
            return p
    return None


def build_dataset_zip(out_zip=OUT_ZIP):
    entries = []
    tmp_extract = None

    fonts_src = _first_existing_dir(FONT_CANDIDATES)
    wheels_src = _first_existing_dir(WHEEL_CANDIDATES)

    # Self-contained fallback: preserve bundled fonts/wheels from an existing dataset.zip if present
    if (not fonts_src or not wheels_src) and os.path.isfile(out_zip):
        tmp_extract = tempfile.mkdtemp(prefix="kd_assets_")
        with zipfile.ZipFile(out_zip, "r") as old_zf:
            for member in old_zf.namelist():
                if member.startswith(("fonts/", "wheels/")) and not member.endswith("/"):
                    old_zf.extract(member, tmp_extract)
        if not fonts_src and os.path.isdir(os.path.join(tmp_extract, "fonts")):
            fonts_src = os.path.join(tmp_extract, "fonts")
        if not wheels_src and os.path.isdir(os.path.join(tmp_extract, "wheels")):
            wheels_src = os.path.join(tmp_extract, "wheels")

    # 1. khula-darwaza project files (excluding build/, __pycache__, .pyc)
    kd_root = os.path.join(REPO, "khula-darwaza")
    for dirpath, dirnames, filenames in os.walk(kd_root):
        dirnames[:] = sorted(d for d in dirnames if d not in ("__pycache__", "build", ".pytest_cache"))
        for fn in sorted(filenames):
            if fn.endswith((".pyc", ".pyo", ".mp4", ".wav")) and "audio" not in dirpath:
                continue
            full = os.path.join(dirpath, fn)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, REPO).replace(os.sep, "/")
            entries.append((full, rel))

    # 1b. Style documentation, so whoever opens the dataset can see how the looks work
    docs_dir = os.path.join(REPO, "docs")
    if os.path.isdir(docs_dir):
        for fn in sorted(os.listdir(docs_dir)):
            if fn.endswith(".md"):
                entries.append((os.path.join(docs_dir, fn), f"docs/{fn}"))

    # 2. Engine scripts
    eng_dir = os.path.join(REPO, "manish-the-tech-horror-studio", "scripts")
    for fn in sorted(os.listdir(eng_dir)):
        if fn.endswith((".py", ".js")):
            full = os.path.join(eng_dir, fn)
            rel = f"manish-the-tech-horror-studio/scripts/{fn}"
            entries.append((full, rel))

    # 3. Bundled TTF fonts (including NotoSansDevanagari Regular & Bold)
    if fonts_src and os.path.isdir(fonts_src):
        for fn in sorted(os.listdir(fonts_src)):
            if fn.lower().endswith(".ttf"):
                entries.append((os.path.join(fonts_src, fn), f"fonts/{fn}"))
    else:
        raise RuntimeError("No bundled fonts directory found for dataset.zip!")

    # 4. Offline wheels
    if wheels_src and os.path.isdir(wheels_src):
        for fn in sorted(os.listdir(wheels_src)):
            if fn.lower().endswith(".whl"):
                entries.append((os.path.join(wheels_src, fn), f"wheels/{fn}"))
    else:
        raise RuntimeError("No offline wheels directory found for dataset.zip!")

    tmp_out = out_zip + ".tmp"
    with zipfile.ZipFile(tmp_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("README_DATASET.md", README)
        for full, rel in entries:
            zf.write(full, rel)
    os.replace(tmp_out, out_zip)

    size_mb = os.path.getsize(out_zip) / (1024 * 1024)
    print(f"Created {out_zip} ({size_mb:.2f} MB, {len(entries) + 1} files)")


if __name__ == "__main__":
    build_dataset_zip()
