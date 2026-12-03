"""Render KHULA DARWAZA Part 1 (supports Dual-T4 NVENC GPU acceleration on Kaggle + CPU fallback).

Usage:
    python film/render.py gpu              Auto-detect 2x T4 GPUs (NVENC) + parallel render + -14 LUFS master
    python film/render.py mix              build/mix.wav  - voice + sound design on the video timeline
    python film/render.py part 0 1 2       build/parts/part_XX.mp4 - chapter parts (video + burned captions + audio)
    python film/render.py all              mix + parallel parts + merge
    python film/render.py merge            concat the parts and master to -14 LUFS
    python film/render.py test 20 24       a short test clip from video time 20 s to 24 s -> build/test.mp4
"""
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
ENGINE = os.path.join(REPO, "manish-the-tech-horror-studio", "scripts")
sys.path[:0] = [HERE, ENGINE]

import numpy as np                      # noqa: E402
import soundfile as sf                  # noqa: E402

import horror_engine as he              # noqa: E402
import shots_base as B                  # noqa: E402
import timeline as TL                   # noqa: E402
import captions as C                    # noqa: E402
import sfx as X                         # noqa: E402

FPS = 30
BUILD = os.environ.get("KHULA_BUILD_DIR") or os.path.join(ROOT, "build")
PARTS = os.path.join(BUILD, "parts")
TIMING = os.path.join(ROOT, "timing.json")
LIPS = os.path.join(ROOT, "lipsync.json")
VOICE = os.path.join(ROOT, "audio", "voiceover.mp3")
HELPER = os.path.join(ENGINE, "helper.js")
FINAL = os.environ.get("KHULA_FINAL_MP4") or os.path.join(ROOT, "khula-darwaza-part1.mp4")
FONTS_DIR = os.environ.get("HORROR_FONTS_DIR") or (
    os.path.join(REPO, "fonts") if os.path.isdir(os.path.join(REPO, "fonts")) else None
)
CAPTIONS_DEFAULT = os.environ.get("KHULA_CAPTIONS", "1").strip().lower() not in ("0", "false", "no")

# Shadow-Noir draws its own subtitle strip (dark band, amber/crimson emphasis words), so
# the cutout_ink ASS track must not be burned in on top of it.
_NOIR_STYLE = (os.environ.get("KHULA_STYLE") or "B").strip().upper() in (
    "NOIR", "SHADOW-NOIR", "SHADOW_NOIR", "N")
ASS_CAPTIONS = CAPTIONS_DEFAULT and not _NOIR_STYLE


def _candidate_ffmpegs():
    cands = []
    env_ff = os.environ.get("HORROR_FFMPEG")
    if env_ff and os.path.isfile(env_ff):
        cands.append(env_ff)
    for p in ("/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg", shutil.which("ffmpeg")):
        if p and os.path.isfile(p) and p not in cands:
            cands.append(p)
    try:
        import imageio_ffmpeg
        p = imageio_ffmpeg.get_ffmpeg_exe()
        if p and os.path.isfile(p) and p not in cands:
            cands.append(p)
    except Exception:
        pass
    return cands or ["ffmpeg"]


def detect_gpus():
    """Return list of (gpu_index_str, gpu_name) visible to NVIDIA driver."""
    vis = os.environ.get("CUDA_VISIBLE_DEVICES")
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=8,
        )
        if res.returncode == 0 and res.stdout.strip():
            gpus = []
            for line in res.stdout.strip().splitlines():
                idx, _, name = line.partition(",")
                gpus.append((idx.strip(), name.strip()))
            if vis is not None and vis.strip() != "":
                allowed = [x.strip() for x in vis.split(",") if x.strip()]
                gpus = [g for g in gpus if g[0] in allowed] or gpus[: len(allowed)]
            return gpus
    except Exception:
        pass
    return []


def _has_raqm():
    try:
        from PIL import features
        return bool(features.check("raqm"))
    except Exception:
        return False


def probe_encoder():
    """Probe real 2-frame BGRA -> H.264 encode across detected T4 GPUs; fall back cleanly to libx264."""
    gpus = detect_gpus()
    ffmpegs = _candidate_ffmpegs()
    raw_two_frames = b"\x00" * (320 * 180 * 4 * 2)
    raqm_ok = _has_raqm()

    probe_ass = None
    if CAPTIONS_DEFAULT:
        with tempfile.NamedTemporaryFile("w", suffix=".ass", encoding="utf-8", delete=False) as af:
            _generate_ass_python([{"start": 0.0, "end": 0.1, "text": "Probe check", "type": "narrator"}], af.name)
            probe_ass = af.name

    try:
        if probe_ass:
            esc_ass = he._ff_escape_filter_path(probe_ass)
            vf_str = f"ass=filename='{esc_ass}',format=yuv420p"
            if FONTS_DIR and os.path.isdir(FONTS_DIR):
                esc_fdir = he._ff_escape_filter_path(FONTS_DIR)
                vf_str = f"ass=filename='{esc_ass}':fontsdir='{esc_fdir}',format=yuv420p"
        else:
            vf_str = "format=yuv420p"

        if gpus:
            for exe in ffmpegs:
                for preset in ("p4", "medium"):
                    ok_all = True
                    for gpu_id, _ in gpus:
                        env = os.environ.copy()
                        env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
                        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
                            tmp_mp4 = tf.name
                        try:
                            cmd = [
                                exe, "-y", "-v", "error",
                                "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "320x180", "-r", "30", "-i", "pipe:0",
                                "-vf", vf_str,
                                "-c:v", "h264_nvenc", "-gpu", "0", "-preset", preset,
                                "-rc", "vbr", "-cq", "20", "-b:v", "0", "-profile:v", "high", "-pix_fmt", "yuv420p",
                                tmp_mp4,
                            ]
                            p = subprocess.run(cmd, input=raw_two_frames, capture_output=True, env=env, timeout=20)
                            if p.returncode != 0 or not os.path.exists(tmp_mp4) or os.path.getsize(tmp_mp4) == 0:
                                ok_all = False
                                break
                        except Exception:
                            ok_all = False
                            break
                        finally:
                            if os.path.exists(tmp_mp4):
                                os.remove(tmp_mp4)
                    if ok_all:
                        return dict(
                            encoder="h264_nvenc",
                            nvenc_preset=preset,
                            ffmpeg_bin=exe,
                            gpus=gpus,
                            raqm_devanagari=raqm_ok,
                            captions=CAPTIONS_DEFAULT,
                        )

        chosen_exe = ffmpegs[0]
        for exe in ffmpegs:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
                tmp_mp4 = tf.name
            try:
                cmd = [
                    exe, "-y", "-v", "error",
                    "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "320x180", "-r", "30", "-i", "pipe:0",
                    "-vf", vf_str,
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    tmp_mp4,
                ]
                p = subprocess.run(cmd, input=raw_two_frames, capture_output=True, timeout=15)
                if p.returncode == 0 and os.path.exists(tmp_mp4) and os.path.getsize(tmp_mp4) > 0:
                    chosen_exe = exe
                    break
            except Exception:
                pass
            finally:
                if os.path.exists(tmp_mp4):
                    os.remove(tmp_mp4)

        return dict(
            encoder="libx264",
            nvenc_preset="p4",
            ffmpeg_bin=chosen_exe,
            gpus=[],
            raqm_devanagari=raqm_ok,
            captions=CAPTIONS_DEFAULT,
        )
    finally:
        if probe_ass and os.path.exists(probe_ass):
            os.remove(probe_ass)


def make_film():
    F = B.build_film(TIMING, LIPS)
    F.finalize()
    return F


def picture_events(F):
    """Sound cues taken from the picture: knocks, camera shakes, flashes."""
    knocks, shakes, flashes = [], [], []
    for sh in F.shots:
        for fx in sh.fx:
            if fx[0] == "knock":
                knocks.append((sh.chapter, fx[1], fx[2]))
            elif fx[0] == "shake":
                shakes.append((sh.chapter, fx[1]))
            elif fx[0] == "flash":
                flashes.append((sh.chapter, fx[1]))
    return knocks, shakes, flashes


def build_mix(F):
    os.makedirs(BUILD, exist_ok=True)
    voice = X.load_voice(VOICE)
    events = X.build_events(F.sent, *picture_events(F)) + X.card_events(F.tl)
    info = X.build_mix(F.tl, voice, events, os.path.join(BUILD, "mix.wav"), sf)
    print("mix:", info, flush=True)
    return info


def part_frames(tl, k):
    v0, v1 = TL.chunk_bounds(tl)[k]
    return int(round(v0 * FPS)), int(round(v1 * FPS))


def _to_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int((sec - int(sec)) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _generate_ass_python(items, ass_path):
    """Pure-Python fallback matching helper.js --generate-ass <json> <ass> cutout_ink byte-for-byte."""
    for it in items:
        if re.search(r"[\u0900-\u097F]", str(it.get("text", ""))):
            raise RuntimeError("Devanagari detected in ASS captions; Roman Hinglish required.")
    header = (
        "[Script Info]\n"
        "Title: Manish The Tech 2D Horror Studio Captions (cutout_ink)\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1920\n"
        "PlayResY: 1080\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Narrator,Liberation Serif,66,&H003BD4FF,&H000000FF,&H00000000,&H80000000,"
        "-1,0,0,0,100,100,1,0,1,4,2,2,80,80,75,1\n"
        "Style: Dialogue,Liberation Serif,66,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,"
        "-1,0,0,0,100,100,1,0,1,4,2,2,80,80,75,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = []
    for it in items:
        style = "Dialogue" if it.get("type") == "dialogue" else "Narrator"
        txt = str(it.get("text", "")).strip()
        txt = re.sub(r"~([^~]+)~", r"{\\c&H0023A6F5&}\1{\\r}", txt)
        txt = re.sub(r"\*([^*]+)\*", r"{\\c&H004639E6&}\1{\\r}", txt)
        lines.append(f"Dialogue: 0,{_to_ass_time(it['start'])},{_to_ass_time(it['end'])},{style},,0,0,0,,{txt}")
    with open(ass_path, "w", encoding="utf-8") as fh:
        fh.write(header + ("\n".join(lines) + "\n" if lines else ""))


def write_ass(F, f0, f1, out_base):
    """Roman Hinglish captions for frames [f0, f1) as an ASS file (times relative to f0)."""
    off = f0 / FPS
    dur = (f1 - f0) / FPS
    items = []
    for c in C.build_cues(F.sent, B.SPEAKERS):
        a = c["start"] + F.tl["offsets"][c["chapter"]] - off
        b = c["end"] + F.tl["offsets"][c["chapter"]] - off
        if b <= 0.0 or a >= dur:
            continue
        items.append(dict(start=round(max(0.0, a), 3), end=round(min(dur, b), 3), text=C.emphasise(c["text"]),
                          type=c["type"]))
    js, ass = out_base + ".captions.json", out_base + ".ass"
    with open(js, "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False, indent=1)
    node_bin = shutil.which("node")
    if node_bin and os.path.isfile(HELPER):
        res = subprocess.run([node_bin, HELPER, "--generate-ass", js, ass, "cutout_ink"], capture_output=True, text=True)
        if res.returncode == 0:
            return ass, len(items)
    _generate_ass_python(items, ass)
    return ass, len(items)


def write_audio(f0, f1, out_wav):
    sr = X.SR
    a = int(round(f0 / FPS * sr))
    n = int(round((f1 - f0) / FPS * sr))
    data, _ = sf.read(os.path.join(BUILD, "mix.wav"), dtype="float32", start=a, frames=n)
    sf.write(out_wav, data, sr, subtype="PCM_16")


def render(
    F,
    f0,
    f1,
    out_mp4,
    base,
    audio=True,
    captions=CAPTIONS_DEFAULT,
    gpu_id=None,
    encoder=None,
    nvenc_preset="p4",
    ffmpeg_bin=None,
    cpu_threads=None,
):
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    ass = write_ass(F, f0, f1, base)[0] if (captions and ASS_CAPTIONS) else None
    wav = base + ".wav" if audio else None
    if audio:
        write_audio(f0, f1, wav)
    tag = f"GPU {gpu_id}" if (encoder == "h264_nvenc" and gpu_id is not None) else (encoder or "CPU")
    r = he.FFmpegPipeRenderer(
        out_mp4,
        1920,
        1080,
        FPS,
        audio_file=wav,
        ass_file=ass,
        fonts_dir=FONTS_DIR,
        gpu_id=gpu_id,
        encoder=encoder,
        nvenc_preset=nvenc_preset,
        ffmpeg_bin=ffmpeg_bin,
        cpu_threads=cpu_threads,
    )
    t0 = time.time()
    for f in range(f0, f1):
        F.render_video(r.ctx, f / FPS)
        r.push_frame()
        if (f - f0) % 600 == 0:
            print("  [%s] %s frame %d/%d  %.1f fps" % (
                tag, os.path.basename(out_mp4), f - f0, f1 - f0,
                (f - f0 + 1) / max(1e-6, time.time() - t0),
            ), flush=True)
    r.close()
    dt = time.time() - t0
    print("wrote [%s] %s  (%d frames, %.1fs, %.1f fps)" % (
        tag, out_mp4, f1 - f0, dt, (f1 - f0) / max(1e-6, dt),
    ), flush=True)


def render_part(F, k, gpu_id=None, encoder=None, nvenc_preset="p4", ffmpeg_bin=None, cpu_threads=None):
    f0, f1 = part_frames(F.tl, k)
    base = os.path.join(PARTS, "part_%02d" % k)
    render(
        F, f0, f1, base + ".mp4", base,
        gpu_id=gpu_id, encoder=encoder, nvenc_preset=nvenc_preset,
        ffmpeg_bin=ffmpeg_bin, cpu_threads=cpu_threads,
    )


def merge(ffmpeg_bin=None):
    os.makedirs(os.path.dirname(os.path.abspath(FINAL)), exist_ok=True)
    files = sorted(f for f in os.listdir(PARTS) if re.match(r"^part_\d+\.mp4$", f, re.I))
    if not files:
        raise RuntimeError(f"No part_XX.mp4 files found in {PARTS}")
    list_path = os.path.join(PARTS, "concat_list.txt")
    with open(list_path, "w", encoding="utf-8") as fh:
        for f in files:
            esc = os.path.abspath(os.path.join(PARTS, f)).replace("'", "'\\''")
            fh.write(f"file '{esc}'\n")
    exe = ffmpeg_bin or _candidate_ffmpegs()[0]
    cmd = [
        exe, "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_path,
        "-c:v", "copy",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        FINAL,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError("merge-parts failed: " + res.stderr[-600:])
    print(f"merged {len(files)} parts -> {FINAL}", flush=True)


def render_parallel(workers=None):
    """Full pipeline across 2x T4 GPUs (or multi-core CPU fallback): mix -> LPT dynamic part queue -> -14 LUFS merge."""
    t_start = time.time()
    hw = probe_encoder()
    gpus = hw["gpus"]
    enc = hw["encoder"]
    preset = hw["nvenc_preset"]
    exe = hw["ffmpeg_bin"]
    cpu_cnt = os.cpu_count() or 2

    if workers is None:
        workers = max(len(gpus) * 2, cpu_cnt) if gpus else max(1, cpu_cnt)

    if gpus:
        gpu_desc = ", ".join(f"GPU {i}: {n}" for i, n in gpus)
        print(f"=== Dual-GPU Mode: {enc} (preset={preset}) on [{gpu_desc}] | workers={workers} | ffmpeg={exe} ===",
              flush=True)
    else:
        print(f"=== CPU Fallback Mode: {enc} | workers={workers} | ffmpeg={exe} ===", flush=True)

    F = make_film()
    mix_path = os.path.join(BUILD, "mix.wav")
    if not os.path.exists(mix_path):
        build_mix(F)
    else:
        print(f"reusing existing mix: {mix_path}", flush=True)

    # Sort parts longest-first (LPT scheduling) so all workers across both GPUs finish nearly simultaneously
    part_Order = sorted(
        range(F.tl["n"]),
        key=lambda k: part_frames(F.tl, k)[1] - part_frames(F.tl, k)[0],
        reverse=True,
    )

    slot_lock = threading.Lock()
    free_slots = list(range(workers))
    cpu_threads = max(1, cpu_cnt // workers)

    def _run_part_subproc(k):
        with slot_lock:
            slot = free_slots.pop(0)
        try:
            gpu_id = gpus[slot % len(gpus)][0] if gpus else None
            cmd = [
                sys.executable, os.path.abspath(__file__),
                "_worker_part", str(k),
                enc, preset, exe,
                "" if gpu_id is None else str(gpu_id),
                str(cpu_threads),
            ]
            env = os.environ.copy()
            env.setdefault("OMP_NUM_THREADS", "1")
            env.setdefault("OPENBLAS_NUM_THREADS", "1")
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
            for line in proc.stdout:
                print(line, end="", flush=True)
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"Part {k} worker exited with status {ret}")
        finally:
            with slot_lock:
                free_slots.append(slot)

    t_render = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_part_subproc, k) for k in part_Order]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    total_frames = sum(part_frames(F.tl, k)[1] - part_frames(F.tl, k)[0] for k in range(F.tl["n"]))
    dt_render = time.time() - t_render
    print(f"all {F.tl['n']} parts rendered: {total_frames} frames in {dt_render:.1f}s ({total_frames / max(1e-6, dt_render):.1f} aggregate fps)",
          flush=True)

    merge(ffmpeg_bin=exe)
    print(f"=== COMPLETE in {time.time() - t_start:.1f}s -> {FINAL} ===", flush=True)


def main(argv):
    cmd = argv[0] if argv else "gpu"
    if cmd in ("gpu", "all"):
        w = int(argv[1]) if len(argv) > 1 else None
        render_parallel(workers=w)
    elif cmd == "mix":
        build_mix(make_film())
    elif cmd == "part":
        hw = probe_encoder()
        F = make_film()
        for idx, k in enumerate(int(a) for a in argv[1:]):
            gid = hw["gpus"][idx % len(hw["gpus"])][0] if hw["gpus"] else None
            render_part(F, k, gpu_id=gid, encoder=hw["encoder"], nvenc_preset=hw["nvenc_preset"],
                        ffmpeg_bin=hw["ffmpeg_bin"])
    elif cmd == "_worker_part":
        k = int(argv[1])
        enc, preset, exe = argv[2], argv[3], argv[4]
        gid = argv[5] if argv[5] != "" else None
        cth = int(argv[6]) if len(argv) > 6 and argv[6] else None
        F = make_film()
        render_part(F, k, gpu_id=gid, encoder=enc, nvenc_preset=preset, ffmpeg_bin=exe, cpu_threads=cth)
    elif cmd == "merge":
        merge()
    elif cmd == "probe":
        print(json.dumps(probe_encoder(), indent=2))
    elif cmd == "test":
        a, b = float(argv[1]), float(argv[2])
        name = argv[3] if len(argv) > 3 else "test"
        hw = probe_encoder()
        gid = hw["gpus"][0][0] if hw["gpus"] else None
        F = make_film()
        mix_path = os.path.join(BUILD, "mix.wav")
        render(
            F, int(round(a * FPS)), int(round(b * FPS)),
            os.path.join(BUILD, name + ".mp4"),
            os.path.join(BUILD, name),
            audio=os.path.exists(mix_path),
            gpu_id=gid, encoder=hw["encoder"], nvenc_preset=hw["nvenc_preset"], ffmpeg_bin=hw["ffmpeg_bin"],
        )
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
