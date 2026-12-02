"""Procedural sound design for KHULA DARWAZA Part 1.

Everything is synthesised with numpy (no samples): rain, dark drones, foley (knocks, steps, creaks, tap water,
phone rings), the crying recording, heartbeat, and stings.  The bed is ducked under the voice and written as one
48 kHz stereo WAV on the video timeline; the render script slices it per part and the merge applies -14 LUFS.
"""
import concurrent.futures
import math
import os
import shutil
import subprocess
import threading

import numpy as np

import timeline as TL

try:
    import torch as _torch
    _CUDA_COUNT = _torch.cuda.device_count() if _torch.cuda.is_available() else 0
except Exception:  # pragma: no cover
    _torch = None
    _CUDA_COUNT = 0

_TLS = threading.local()

SR = 48000
TAU = 2.0 * math.pi


def _resolve_ffmpeg_bin():
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


# ---------------------------------------------------------------------------------------------- basics
def _n(dur):
    return max(1, int(round(dur * SR)))


def _t(dur):
    return np.arange(_n(dur)) / SR


def _rng(seed):
    return np.random.default_rng(seed)


def _bp(x, lo, hi):
    """Zero-phase band filter (smooth Butterworth-like magnitude); uses CUDA cuFFT on T4 GPUs when available."""
    n = len(x)
    dev = getattr(_TLS, "cuda_dev", None)
    if _CUDA_COUNT > 0 and dev is not None and n >= 16384:
        with _torch.no_grad():
            xt = _torch.as_tensor(np.asarray(x, dtype=np.float64), device=dev)
            X = _torch.fft.rfft(xt)
            f = _torch.fft.rfftfreq(n, d=1.0 / SR, device=dev, dtype=_torch.float64)
            g = _torch.ones_like(f)
            if lo > 0:
                g = g * (1.0 / (1.0 + (lo / _torch.clamp(f, min=1e-6)) ** 6))
            if hi < SR * 0.49:
                g = g * (1.0 / (1.0 + (f / hi) ** 6))
            return _torch.fft.irfft(X * g, n=n).cpu().numpy()

    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    g = np.ones_like(f)
    if lo > 0:
        g *= 1.0 / (1.0 + (lo / np.maximum(f, 1e-6)) ** 6)
    if hi < SR * 0.49:
        g *= 1.0 / (1.0 + (f / hi) ** 6)
    return np.fft.irfft(X * g, n)


def _lp(x, fc):
    return _bp(x, 0.0, fc)


def _hp(x, fc):
    return _bp(x, fc, SR * 0.49)


def _fade(x, a=0.005, b=0.005):
    y = np.array(x, dtype=np.float64)
    na, nb = min(len(y) // 2, _n(a)), min(len(y) // 2, _n(b))
    if na > 0:
        y[:na] *= np.linspace(0.0, 1.0, na)
    if nb > 0:
        y[-nb:] *= np.linspace(1.0, 0.0, nb)
    return y


def _phase(freq):
    return TAU * np.cumsum(freq) / SR


def _sweep(f0, f1, dur, curve=1.0):
    t = _t(dur)
    u = (t / dur) ** curve
    return np.sin(_phase(f0 + (f1 - f0) * u))


def _rms_db(x):
    return 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(np.square(x))))))


def _norm_rms(x, db):
    return x * (10.0 ** (db / 20.0) / max(1e-9, float(np.sqrt(np.mean(np.square(x))))))


def _norm_peak(x, db):
    return x * (10.0 ** (db / 20.0) / max(1e-9, float(np.max(np.abs(x)))))


# ---------------------------------------------------------------------------------------------- beds
def rain(dur, seed=1):
    n = _n(dur)
    r = _rng(seed)
    t = np.arange(n) / SR
    y = _bp(r.standard_normal(n), 700, 9000) * 0.55 + _bp(r.standard_normal(n), 120, 700) * 0.22
    gust = 0.86 + 0.14 * np.sin(TAU * 0.11 * t + 1.3) * np.sin(TAU * 0.047 * t)
    return y * gust


def drone(dur, f=55.0, seed=0):
    t = _t(dur)
    r = _rng(seed)
    y = (np.sin(TAU * f * t) + 0.6 * np.sin(TAU * f * 1.5 * t + 0.7) + 0.35 * np.sin(TAU * f * 2.003 * t)
         + 0.25 * np.sin(TAU * f * 0.5 * t))
    y *= 0.8 + 0.2 * np.sin(TAU * 0.09 * t)
    y += 0.12 * _bp(r.standard_normal(len(t)), 60, 240)
    return y


def eerie(dur, f=311.1, seed=0):
    t = _t(dur)
    y = (np.sin(TAU * f * t) + np.sin(TAU * f * 1.0595 * t + 1.0)
         + 0.4 * np.sin(TAU * f * 2.02 * t) * (0.5 + 0.5 * np.sin(TAU * 0.3 * t)))
    return y * (0.75 + 0.25 * np.sin(TAU * 0.21 * t))


def pad(dur, freqs=(220.0, 261.63, 329.63), seed=0):
    t = _t(dur)
    r = _rng(seed)
    y = np.zeros(len(t))
    for f in freqs:
        y += np.sin(TAU * f * t + r.uniform(0, TAU)) + 0.3 * np.sin(TAU * f * 2 * t + r.uniform(0, TAU))
    return y * (0.8 + 0.2 * np.sin(TAU * 0.17 * t))


def day(dur, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    r = _rng(seed)
    y = _bp(r.standard_normal(n), 180, 1400) * 0.22 * (0.8 + 0.2 * np.sin(TAU * 0.13 * t))
    c = 0.8
    while c < dur - 0.7:
        for _ in range(int(r.integers(2, 5))):
            L = r.uniform(0.05, 0.11)
            tt = _t(L)
            f0 = r.uniform(2600, 4300)
            f1 = f0 * r.uniform(0.8, 1.25)
            seg = np.sin(_phase(np.linspace(f0, f1, len(tt)))) * np.sin(math.pi * tt / L) ** 2 * r.uniform(0.4, 1.0)
            i = _n(c)
            m = min(len(seg), n - i)
            if m > 0:
                y[i:i + m] += seg[:m] * 0.5
            c += r.uniform(0.09, 0.16)
        c += r.uniform(1.6, 4.5)
    return y


def crickets(dur, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, rate, ph0 in ((4200, 2.1, 0.0), (4750, 1.7, 0.6), (3900, 2.6, 1.1)):
        gate = _lp((np.sin(TAU * rate * t + ph0) > 0.55).astype(np.float64), 150)
        trill = 0.5 + 0.5 * np.sign(np.sin(TAU * 38 * t))
        y += np.sin(TAU * f * t) * gate * trill * (0.6 + 0.4 * np.sin(TAU * 0.23 * t + f))
    return y


def tick(dur, period=1.0):
    n = _n(dur)
    y = np.zeros(n)
    k = 0
    while k * period < dur:
        tt = _t(0.05)
        f = 1500 if k % 2 == 0 else 1250
        seg = np.sin(TAU * f * tt) * np.exp(-tt / 0.006) + 0.4 * np.sin(TAU * f * 2.7 * tt) * np.exp(-tt / 0.003)
        i = _n(k * period)
        m = min(len(seg), n - i)
        y[i:i + m] += seg[:m]
        k += 1
    return y


def snore(dur, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    x = _bp(_rng(seed).standard_normal(n), 90, 420)
    u = (t % 2.4) / 2.4
    env = np.where(u < 0.45, np.sin(math.pi * u / 0.45) ** 2,
                   0.55 * np.sin(math.pi * (u - 0.5) / 0.5) ** 2 * (u > 0.5))
    rattle = 0.6 + 0.4 * np.sign(np.sin(TAU * 24 * t)) * (u < 0.45)
    return x * env * rattle


def water(dur, seed=0):
    n = _n(dur)
    r = _rng(seed)
    g = _lp(np.abs(r.standard_normal(n)), 14)
    g /= max(1e-9, g.max())
    y = _bp(r.standard_normal(n), 1200, 8000) * 0.6 * (0.6 + 0.4 * g)
    y += _bp(r.standard_normal(n), 150, 500) * 0.5 * (0.4 + g)
    return y


def rustle(dur, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    r = _rng(seed)
    x = _hp(r.standard_normal(n), 1800)
    env = np.zeros(n)
    for _ in range(int(dur / 0.45) + 1):
        c = r.uniform(0.1, max(0.2, dur - 0.1))
        env += np.exp(-((t - c) / r.uniform(0.05, 0.12)) ** 2) * r.uniform(0.4, 1.0)
    return x * env


def sob(dur, seed=0):
    """The crying recording: short falling sobs through a small speaker."""
    n = _n(dur)
    r = _rng(seed)
    y = np.zeros(n)
    c = 0.15
    while c < dur - 0.5:
        L = r.uniform(0.32, 0.5)
        tt = _t(L)
        u = tt / L
        f = r.uniform(430, 520) * (1 - 0.28 * u) * (1 + 0.025 * np.sin(TAU * 6.5 * tt))
        ph = _phase(f)
        src = sum(np.sin(k * ph) / k for k in range(1, 12))
        env = np.sin(math.pi * u) ** 1.5
        seg = _bp(src * env, 600, 1100) + 0.6 * _bp(src * env, 1100, 1900) + 0.25 * _bp(src * env, 2400, 3200)
        seg += 0.25 * _bp(r.standard_normal(len(tt)), 900, 4000) * env
        i = _n(c)
        m = min(len(seg), n - i)
        if m > 0:
            y[i:i + m] += seg[:m] * r.uniform(0.6, 1.0)
        c += L + r.uniform(0.25, 0.5)
    return _bp(y, 350, 3200)


def hum(dur, seed=0):
    t = _t(dur)
    f = 392.0 * (1 + 0.012 * np.sin(TAU * 5.2 * t)) * (1 + 0.03 * np.sin(TAU * 0.35 * t))
    ph = _phase(f)
    return np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)


def heartbeat(dur, bpm=76.0):
    n = _n(dur)
    y = np.zeros(n)
    beat = 60.0 / bpm
    lub = (_sweep(120, 52, 0.16) + 0.4 * _sweep(240, 104, 0.16)) * np.exp(-_t(0.16) / 0.05)
    dub = (_sweep(100, 44, 0.14) + 0.4 * _sweep(200, 88, 0.14)) * np.exp(-_t(0.14) / 0.04) * 0.7
    k = 0
    while k * beat + 0.5 < dur:
        for off, w in ((0.0, lub), (0.26, dub)):
            i = _n(k * beat + off)
            m = min(len(w), n - i)
            if m > 0:
                y[i:i + m] += w[:m]
        k += 1
    return y


def riser(dur=1.2, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    u = t / dur
    y = np.sin(_phase(180.0 * (1 + 2.2 * u ** 2))) * 0.5 + _bp(_rng(seed).standard_normal(n), 800, 8000) * 0.6
    return y * u ** 2.5


# ---------------------------------------------------------------------------------------------- hits
def sting(kind="big", seed=0):
    r = _rng(seed)
    if kind == "sub":
        dur = 1.5
        t = _t(dur)
        return _sweep(78, 34, dur, 0.45) * np.exp(-t / 0.5) * (1 - np.exp(-t / 0.004))
    if kind == "soft":
        dur = 3.0
        t = _t(dur)
        y = sum(a * np.sin(TAU * f * t + r.uniform(0, TAU)) for f, a in ((196.0, 1.0), (207.65, 0.8), (403.0, 0.35)))
        return y * (1 - np.exp(-t / 0.25)) * np.exp(-t / 1.4)
    dur = 3.2
    t = _t(dur)
    freqs = (98.0, 103.8, 207.7, 220.0, 311.1, 466.2)
    y = sum(np.sin(TAU * f * t + r.uniform(0, TAU)) / (1 + 0.35 * i) for i, f in enumerate(freqs))
    y += 0.5 * _bp(r.standard_normal(len(t)), 300, 5000) * np.exp(-t / 0.25)
    y *= (1 - np.exp(-t / 0.006)) * np.exp(-t / 1.1)
    sub = np.sin(_phase(70.0 * np.exp(-t / 0.5) + 36.0)) * np.exp(-t / 0.6)
    return y * 0.6 + sub * 0.9


def knock(seed=0):
    dur = 0.35
    t = _t(dur)
    y = sum(a * np.sin(TAU * f * t) * np.exp(-t / d)
            for f, a, d in ((165, 1.0, 0.045), (290, 0.6, 0.03), (520, 0.35, 0.018), (910, 0.2, 0.01)))
    return y + 0.5 * _bp(_rng(seed).standard_normal(len(t)), 800, 5000) * np.exp(-t / 0.004)


def thud(seed=0):
    dur = 0.5
    t = _t(dur)
    y = _sweep(110, 48, dur, 0.4) * np.exp(-t / 0.09)
    return y + 0.4 * _bp(_rng(seed).standard_normal(len(t)), 150, 1200) * np.exp(-t / 0.02)


def ring(n=1, on=0.42, off=0.28):
    dur = n * (on + off)
    t = _t(dur)
    car = np.sin(TAU * 400 * t) + np.sin(TAU * 450 * t)
    gate = _lp(((t % (on + off)) < on).astype(np.float64), 120)
    return _bp(car * (0.6 + 0.4 * np.sign(np.sin(TAU * 25 * t))) * gate * 0.5, 300, 3400)


def ding():
    dur = 1.1
    t = _t(dur)
    a = np.sin(TAU * 1318.5 * t) * np.exp(-t / 0.22)
    b = np.sin(TAU * 1760.0 * t) * np.exp(-np.maximum(t - 0.14, 0) / 0.3) * (t >= 0.14)
    return a + b


def beep(n=1, on=0.22, off=0.18, f=480.0):
    dur = n * (on + off)
    t = _t(dur)
    gate = _lp(((t % (on + off)) < on).astype(np.float64), 150)
    return np.sin(TAU * f * t) * gate


def engine(dur, f0=58.0, f1=None, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    r = _rng(seed)
    f1 = f0 if f1 is None else f1
    wob = 0.03 * np.sin(TAU * 7 * t) + 0.16 * _lp(r.standard_normal(n), 12)
    ph = _phase(np.linspace(f0, f1, n) * (1 + wob))
    y = sum(np.sin(k * ph) / k for k in range(1, 9)) * 0.6
    y = _lp(y + _bp(r.standard_normal(n), 80, 900) * 0.35, 1200)
    return _fade(y, 0.35, min(0.9, dur / 3))


def step(seed=0, wet=False):
    dur = 0.22
    t = _t(dur)
    r = _rng(seed)
    y = np.sin(TAU * 95 * t) * np.exp(-t / 0.03) + 0.5 * _bp(r.standard_normal(len(t)), 300, 2500) * np.exp(-t / 0.02)
    if wet:
        y += 0.35 * _bp(r.standard_normal(len(t)), 1500, 7000) * np.exp(-((t - 0.05) / 0.03) ** 2)
    return y


def creak(dur, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    r = _rng(seed)
    f = 380 + 260 * np.sin(TAU * 0.9 * t + 0.4) + 360 * _lp(r.standard_normal(n), 6)
    saw = 2 * ((_phase(np.maximum(f, 80)) / TAU) % 1.0) - 1
    stick = 0.55 + 0.45 * np.sign(np.sin(TAU * (18 + 10 * t / dur) * t))
    return _fade(_bp(saw * stick, 300, 3000), 0.08, 0.25)


def clink(seed=0):
    dur = 0.5
    t = _t(dur)
    r = _rng(seed)
    y = sum(a * np.sin(TAU * f * t + r.uniform(0, TAU)) * np.exp(-t / d)
            for f, a, d in ((1870, 1.0, 0.09), (2950, 0.7, 0.07), (4410, 0.5, 0.05), (6230, 0.3, 0.03)))
    return y + 0.4 * _bp(r.standard_normal(len(t)), 2000, 9000) * np.exp(-t / 0.004)


def clank(seed=0):
    dur = 0.7
    t = _t(dur)
    r = _rng(seed)
    y = sum(a * np.sin(TAU * f * t + r.uniform(0, TAU)) * np.exp(-t / d)
            for f, a, d in ((420, 1.0, 0.12), (930, 0.7, 0.09), (1570, 0.5, 0.06), (2380, 0.3, 0.04)))
    y += 0.6 * _bp(r.standard_normal(len(t)), 500, 6000) * np.exp(-t / 0.01)
    return y + 0.8 * _sweep(120, 50, dur, 0.4) * np.exp(-t / 0.08)


def whoosh(dur=0.6, seed=0):
    n = _n(dur)
    t = np.arange(n) / SR
    u = t / dur
    x = _rng(seed).standard_normal(n)
    return (_bp(x, 300, 1500) * (1 - u) + _bp(x, 1500, 7000) * u) * np.sin(math.pi * u) ** 2


def tinnitus(dur):
    t = _t(dur)
    return np.sin(TAU * 3150 * t) * np.exp(-t / (dur / 2.5))


def boom(seed=5):
    dur = 3.0
    t = _t(dur)
    y = _sweep(90, 34, dur, 0.5) * np.exp(-t / 0.9)
    return y + 0.3 * _bp(_rng(seed).standard_normal(len(t)), 200, 2500) * np.exp(-t / 0.12)


# ---------------------------------------------------------------------------------------------- score
BEDS = {"rain": (-27, 18), "drone": (-27, 12), "eerie": (-27, 14), "pad": (-28, 14), "day": (-32, 14),
        "crickets": (-34, 14), "tick": (-44, 10), "snore": (-30, 14), "water": (-27, 14), "sob": (-30, 12),
        "hum": (-28, 10), "heartbeat": (-17, 8), "riser": (-24, 6)}
HITS = {"sting": (-9, 3), "knock": (-9, 8), "thud": (-12, 8), "ring": (-15, 6), "ding": (-13, 6),
        "beep": (-22, 6), "engine": (-15, 8), "step": (-19, 8), "creak": (-16, 8), "clink": (-15, 8),
        "clank": (-12, 8), "whoosh": (-17, 6), "tinnitus": (-25, 4), "boom": (-8, 0), "rustle": (-20, 8)}
STEREO_BEDS = {"rain", "day", "crickets"}
PEAK_KINDS = {"heartbeat", "boom"}          # normalised by peak even when they are laid out as beds
STING_TRIM_DB = -5.0                        # stings sit a little under the voice so the narration stays clear


def build_events(sent, knock_spans=(), shake_times=(), flash_times=()):
    """Sound events in script time: [{'kind', 'ch', 't0', 't1', 'db', 'duck', 'bed', 'args'}]."""
    s = lambda i: sent[i]["start"]
    e = lambda i: sent[i]["end"]
    ch = lambda i: sent[i]["chapter"]
    ev = []

    def bed(name, i0, i1, t0=None, t1=None, db=None, duck=None, **a):
        d, dk = BEDS[name]
        ev.append(dict(kind=name, ch=ch(i0), t0=s(i0) if t0 is None else t0, t1=e(i1) if t1 is None else t1,
                       db=d if db is None else db, duck=dk if duck is None else duck, bed=True, args=a))

    def hit(name, i, off=0.0, dur=None, db=None, **a):
        d, duck = HITS[name]
        t = s(i) + off
        ev.append(dict(kind=name, ch=ch(i), t0=t, t1=t if dur is None else t + dur,
                       db=d if db is None else db, duck=duck, bed=False, args=a))

    # ---- chapter 1: the first night -------------------------------------------------------------
    bed("rain", 0, 31)
    bed("drone", 0, 31, f=55.0)
    hit("engine", 6, off=-0.4, dur=e(6) - s(6) + 1.3, f0=70, f1=46)
    bed("snore", 9, 9, t1=e(9) + 0.8)
    for k in range(7):
        hit("step", 11, off=0.15 + k * (e(11) - s(11) - 0.2) / 7, wet=True)
    hit("sting", 12, kind="sub", db=-14)
    hit("creak", 13, dur=1.1)
    hit("creak", 15, dur=e(15) - s(15))
    bed("eerie", 17, 22, f=311.1)
    hit("sting", 17, kind="big", db=-8)
    hit("thud", 21, off=(e(21) - s(21)) * 0.7)
    hit("sting", 22, kind="sub", db=-12)
    hit("thud", 24, off=(e(24) - s(24)) * 0.6, db=-13)
    bed("heartbeat", 25, 27, bpm=84)
    for k in range(9):
        hit("step", 28, off=k * (e(29) - s(28)) / 9, db=-17)
    hit("sting", 30, kind="soft", db=-13)
    bed("heartbeat", 30, 31, bpm=78)
    # ---- chapter 2: no sleep, Guddu, the voice ----------------------------------------------------
    bed("drone", 32, 58, f=49.0, db=-33)
    bed("rain", 32, 34, db=-36)
    bed("eerie", 33, 34, f=329.6)
    hit("ring", 35, off=-0.7, n=1, db=-17)
    hit("ding", 38)
    hit("engine", 42, off=-1.2, dur=2.6, f0=66, f1=50, db=-16)
    hit("engine", 52, dur=e(52) - s(52) + 2.2, f0=52, f1=96, db=-14)
    bed("eerie", 55, 57, f=311.1, db=-30)
    bed("heartbeat", 55, 57, bpm=80, db=-14)
    hit("sting", 58, kind="soft", db=-11)
    # ---- chapter 3: the gate, Ramu Kaka, Vivek ---------------------------------------------------
    bed("day", 59, 86)
    hit("whoosh", 75, off=-0.2)
    hit("sting", 75, kind="soft", db=-13)
    hit("sting", 85, kind="soft", db=-11)
    bed("heartbeat", 85, 86, bpm=76, db=-15)
    # ---- chapter 4: Maa, the note, the call, the shadow -------------------------------------------
    bed("rain", 87, 113)
    bed("drone", 87, 113, f=51.9, db=-32)
    hit("ring", 87, off=-0.6, n=1, db=-18)
    hit("beep", 91, off=0.3, db=-17)
    hit("ding", 92, db=-12)
    hit("sting", 97, kind="big", db=-10)
    hit("ring", 98, n=3)
    hit("sting", 101, kind="big", db=-8)
    hit("sting", 101, kind="sub", db=-10)
    hit("beep", 102, off=0.5, db=-16)
    hit("ring", 103, n=2, db=-16)
    hit("beep", 104, off=0.3, n=3, db=-16)
    bed("eerie", 105, 106, f=349.2)
    bed("heartbeat", 109, 112, bpm=88, db=-13)
    for k in range(4):
        hit("step", 109, off=0.5 + k * 0.62, db=-22)
    hit("sting", 113, kind="soft", db=-11)
    # ---- chapter 5: Saleem, Balwinder -----------------------------------------------------------
    bed("tick", 114, 128)
    bed("drone", 114, 128, f=46.2, db=-34)
    bed("sob", 123, 124, db=-31)
    hit("sting", 124, kind="soft", db=-14)
    bed("crickets", 129, 140)
    bed("hum", 132, 133)
    hit("sting", 135, kind="soft", db=-12)
    hit("sting", 136, kind="big", db=-8)
    bed("heartbeat", 135, 136, bpm=92, db=-12)
    hit("clink", 137, off=0.9)
    bed("heartbeat", 138, 140, bpm=76, db=-15)
    hit("sting", 141, kind="soft", db=-10)
    # ---- chapter 6: the third night -------------------------------------------------------------
    bed("rain", 142, 174)
    bed("drone", 142, 174, f=55.0)
    hit("ding", 142)
    hit("creak", 147, dur=1.4, db=-15)
    hit("sting", 148, kind="sub", db=-11)
    bed("sob", 148, 157, db=-33)
    hit("sting", 154, kind="big", db=-9)
    bed("heartbeat", 155, 157, bpm=90, db=-13)
    hit("thud", 158, off=0.25, db=-11)
    for k in range(4):
        hit("step", 160, off=k * 0.55, db=-22)
    bed("water", 162, 163, t1=e(163) + 0.6)
    bed("eerie", 166, 170, f=369.9, db=-30)
    hit("rustle", 168, dur=e(169) - s(168) + 0.5, db=-19)
    bed("heartbeat", 171, 172, bpm=84, db=-14)
    hit("sting", 173, kind="soft", db=-11)
    hit("sting", 174, kind="big", db=-9)
    # ---- chapter 7: the morning after -----------------------------------------------------------
    bed("day", 175, 203)
    hit("sting", 178, kind="soft", db=-14)
    hit("whoosh", 180, db=-18)
    hit("sting", 186, kind="big", db=-10)
    bed("heartbeat", 186, 191, bpm=88, db=-13)
    hit("sting", 191, kind="sub", db=-10)
    hit("sting", 192, kind="sub", db=-12)
    hit("sting", 196, kind="big", db=-9)
    bed("eerie", 198, 198, f=311.1)
    hit("sting", 202, kind="soft", db=-11)
    hit("sting", 203, kind="soft", db=-10)
    # ---- chapter 8: Megha ------------------------------------------------------------------------
    bed("drone", 204, 232, f=58.3, db=-30)
    bed("rain", 204, 206, db=-36)
    hit("creak", 205, dur=1.6, db=-15)
    bed("pad", 206, 209, freqs=(196.0, 246.94, 293.66), db=-32)
    hit("sting", 207, kind="soft", db=-13)
    hit("clank", 208, off=0.5, db=-15)
    hit("rustle", 213, dur=1.2, db=-20)
    bed("sob", 214, 215, db=-26, duck=8)
    bed("pad", 217, 217, freqs=(220.0, 261.63, 329.63), db=-30)
    bed("heartbeat", 218, 224, bpm=86, db=-13)
    hit("sting", 224, kind="big", db=-7)
    hit("sting", 224, kind="sub", db=-9)
    bed("heartbeat", 225, 225, bpm=110, db=-11)
    hit("tinnitus", 225, dur=e(225) - s(225) + 0.5)
    hit("clank", 227, off=0.7, db=-12)
    bed("heartbeat", 228, 232, bpm=96, db=-12)
    bed("riser", 231, 232)
    hit("sting", 232, kind="big", db=-7)
    # ---- from the picture: knocks, shakes, flashes ------------------------------------------------
    for ch_, t0, t1 in knock_spans:
        k = 0
        while t0 + k / 2.6 < t1 - 1e-6:
            ev.append(dict(kind="knock", ch=ch_, t0=t0 + k / 2.6, t1=t0 + k / 2.6 + 0.35, db=-9, duck=8, bed=False,
                           args=dict(seed=k)))
            k += 1
    for ch_, t0 in shake_times:
        ev.append(dict(kind="sting", ch=ch_, t0=t0, t1=t0 + 1.5, db=-12, duck=3, bed=False, args=dict(kind="sub")))
    for ch_, t0 in flash_times:
        ev.append(dict(kind="whoosh", ch=ch_, t0=t0 - 0.15, t1=t0 + 0.45, db=-17, duck=6, bed=False, args={}))
    return ev


def card_events(tl):
    """Title and chapter cards (already in video time): a riser into a low boom, then a heartbeat."""
    ev = []

    def add(kind, t0, t1, db, duck, bed, **a):
        ev.append(dict(kind=kind, ch=None, t0=t0, t1=t1, db=db, duck=duck, bed=bed, args=a))

    add("boom", 0.25, 3.25, -17, 0, False)
    add("heartbeat", 0.7, TL.TITLE_DUR - 0.1, -19, 0, True, bpm=62)
    for k, (a, b, _) in enumerate(tl["cards"]):
        last = k == tl["n"] - 1
        add("riser", a - 1.0, a, -22, 6, True)
        add("boom", a, a + 3.0, -15, 0, False)
        add("heartbeat", a + 0.25, min(b, a + (4.4 if last else 2.7)), -18, 0, True, bpm=70)
        if last:
            add("pad", a + 0.3, b - 0.1, -29, 0, True, freqs=(110.0, 164.81, 220.0, 261.63))
    return ev


def _render_event(ev, seed):
    kind, args = ev["kind"], dict(ev["args"])
    dur = max(0.02, ev["t1"] - ev["t0"])
    if kind == "sting":
        args.setdefault("seed", seed)
        y = sting(**args)
    elif kind in ("whoosh", "tinnitus", "engine", "creak", "rustle", "riser"):
        y = globals()[kind](dur, **args)
    elif kind in ("knock", "thud", "step", "clink", "clank", "boom", "ding", "ring", "beep"):
        y = globals()[kind](**args)
    else:
        y = globals()[kind](dur, **args)
    db = ev["db"] + (STING_TRIM_DB if kind == "sting" else 0.0)
    if ev["bed"] and kind not in PEAK_KINDS:
        y = _norm_rms(y, db)
        y = _fade(y, min(0.6, dur / 3), min(0.6, dur / 3))
    else:
        y = _norm_peak(_fade(y, 0.003, 0.02), db)
    return y


def load_voice(path):
    """Decode the voiceover to 48 kHz mono float32."""
    exe = _resolve_ffmpeg_bin()
    raw = subprocess.run([exe, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def _speech_curve(v):
    """0 in silence, 1 under speech (fast attack, slow release), at the sample rate."""
    w = 2400                                    # 50 ms
    c = np.cumsum(np.concatenate([[0.0], v * v]))
    env = np.sqrt(np.maximum((c[w:] - c[:-w]) / w, 0.0))
    env = np.concatenate([np.full(w // 2, env[0]), env, np.full(len(v) - len(env) - w // 2, env[-1])])
    g = np.clip((20.0 * np.log10(np.maximum(env, 1e-6)) + 36.0) / 10.0, 0.0, 1.0)   # 0 below -36 dB, 1 above -26 dB
    step = 48                                   # smooth at 1 kHz, then interpolate back
    gs = np.maximum(_lp(g[::step], 12.0), _lp(g[::step], 0.9))
    return np.interp(np.arange(len(v)), np.arange(len(gs)) * step, gs)


def build_mix(tl, voice, events, out_wav, sf):
    """Place the voice and the sound events on the video timeline and write the stereo mix."""
    total = tl["total"]
    n = int(math.ceil(total * SR)) + SR // 10
    v = np.zeros(n, dtype=np.float32)
    for k, (cs, ce) in tl["chapters"].items():
        a = int(round((tl["offsets"][k] + cs) * SR))
        seg = voice[int(round(cs * SR)):int(round(ce * SR))]
        m = min(len(seg), n - a)
        v[a:a + m] += seg[:m].astype(np.float32)
    if _CUDA_COUNT > 0:
        _TLS.cuda_dev = "cuda:0"
    g = _speech_curve(v.astype(np.float64)).astype(np.float32)
    out = np.stack([v, v], axis=1)

    workers = max(2, (_CUDA_COUNT * 2) if _CUDA_COUNT > 0 else (os.cpu_count() or 2))

    def _synth_one(idx_ev):
        i, ev = idx_ev
        if _CUDA_COUNT > 0:
            _TLS.cuda_dev = f"cuda:{i % _CUDA_COUNT}"
        t0 = ev["t0"] if ev["ch"] is None else TL.video_time(tl, ev["t0"], ev["ch"])
        a = int(round(t0 * SR))
        if a >= n or a < 0:
            return None
        y = _render_event(ev, seed=1000 + i)
        z = None
        if ev["kind"] in STEREO_BEDS:
            z = _render_event(dict(ev, args=dict(ev["args"], seed=ev["args"].get("seed", 0) + 77)), seed=2000 + i)
        eff_duck = 6.0 if ev["kind"] == "sting" else ev["duck"]
        return a, eff_duck, y, z

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        rendered = list(pool.map(_synth_one, enumerate(events)))

    for item in rendered:
        if item is None:
            continue
        a, eff_duck, y, z = item
        m = min(len(y), n - a)
        duck = 10.0 ** (-(eff_duck * g[a:a + m]) / 20.0)
        if z is not None:
            out[a:a + m, 0] += (y[:m] * duck).astype(np.float32)
            out[a:a + m, 1] += (z[:m] * duck).astype(np.float32)
        else:
            s = (y[:m] * duck).astype(np.float32)
            out[a:a + m, 0] += s
            out[a:a + m, 1] += s

    peak = float(np.max(np.abs(out)))
    if peak > 0.97:
        out *= np.float32(0.97 / peak)
    sf.write(out_wav, out, SR, subtype="PCM_16")
    return dict(seconds=n / SR, peak=min(peak, 0.97), events=len(events), cuda_gpus=_CUDA_COUNT)
