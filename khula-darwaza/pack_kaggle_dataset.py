#!/usr/bin/env python3
"""Package KHULA DARWAZA (Part 1) + engine + fonts + offline wheels into /home/user/claude-skills/dataset.zip for Kaggle."""
import os
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ZIP = os.path.join(REPO, "dataset.zip")
FONTS_SRC = "/home/user/fonts"
WHEELS_SRC = "/tmp/pkg_check"

README = """# KHULA DARWAZA (Part 1) — Kaggle Dual-T4 GPU Render Dataset

Attach this dataset to `khula-darwaza-kaggle-t4x2.ipynb` on Kaggle with Accelerator set to **GPU T4 x2**.

## Contents
- `khula-darwaza/`: Storyboard (`film/ch1.py`–`ch8.py`), director, procedural SFX, captions, voiceover (`audio/voiceover.mp3`), `timing.json`, and `lipsync.json`.
- `manish-the-tech-horror-studio/scripts/`: 2D puppet & vector engine (`horror_engine.py`, `helper.js`) with Dual-GPU `h264_nvenc` support.
- `fonts/`: Bundled `Liberation Serif`, `Noto Sans`, `Noto Sans Devanagari`, and `Tinos` TTF fonts for Cairo & FFmpeg `libass`.
- `wheels/`: Offline Python wheels (`cairocffi`, `soundfile`, `cffi`, `pycparser`) for Python 3.10–3.13.
"""


def build_dataset_zip(out_zip=OUT_ZIP):
    entries = []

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

    # 2. Engine scripts
    eng_dir = os.path.join(REPO, "manish-the-tech-horror-studio", "scripts")
    for fn in sorted(os.listdir(eng_dir)):
        if fn.endswith((".py", ".js")):
            full = os.path.join(eng_dir, fn)
            rel = f"manish-the-tech-horror-studio/scripts/{fn}"
            entries.append((full, rel))

    # 3. Bundled TTF fonts
    if os.path.isdir(FONTS_SRC):
        for fn in sorted(os.listdir(FONTS_SRC)):
            if fn.lower().endswith(".ttf"):
                entries.append((os.path.join(FONTS_SRC, fn), f"fonts/{fn}"))

    # 4. Offline wheels
    if os.path.isdir(WHEELS_SRC):
        for fn in sorted(os.listdir(WHEELS_SRC)):
            if fn.lower().endswith(".whl"):
                entries.append((os.path.join(WHEELS_SRC, fn), f"wheels/{fn}"))

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("README_DATASET.md", README)
        for full, rel in entries:
            zf.write(full, rel)

    size_mb = os.path.getsize(out_zip) / (1024 * 1024)
    print(f"Created {out_zip} ({size_mb:.2f} MB, {len(entries) + 1} files)")


if __name__ == "__main__":
    build_dataset_zip()
