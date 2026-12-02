#!/usr/bin/env python3
"""
Forced alignment of the Hindi voiceover against the script (no ASR model needed).

Observed  : speech segments (start/end) from energy-based silence detection.
Expected  : clause durations modelled as  a * aksharas + b  (fitted by search).
Alignment : monotonic DTW allowing clause merges (the TTS often joins short clauses
            without a pause) and extra segments (pauses at commas / quotes).

Output    : timing.json  ->  [{"idx", "chapter", "text", "start", "end", "words"}]
"""
import json
import re
import subprocess
import sys

import numpy as np

FFMPEG = "/home/user/bin/ffmpeg"
VIRAMA = "\u094D"


def load_audio(path, sr=16000):
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0, sr


def speech_segments(x, sr, thr_db=-38.0, min_sil_ms=150):
    hop = sr // 100
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / rms.max())
    sil = db < thr_db
    runs, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]:
                j += 1
            if (j - i) * 10 >= min_sil_ms:
                runs.append((i, j))
            i = j
        else:
            i += 1
    segs, prev = [], 0
    for a, b in runs:
        if a > prev:
            segs.append((prev * 0.01, a * 0.01))
        prev = b
    if prev < n:
        segs.append((prev * 0.01, n * 0.01))
    return segs


def aksharas(s):
    c, prev_vir = 0, False
    for ch in s:
        o = ord(ch)
        if ch == VIRAMA:
            prev_vir = True
            continue
        if 0x0904 <= o <= 0x0939 or 0x0958 <= o <= 0x0961:
            if not prev_vir:
                c += 1
            prev_vir = False
        elif ch.isdigit() or ch.isalpha():
            c += 1
            prev_vir = False
        else:
            prev_vir = False
    return c


def split_sentences(line):
    """Split on । ? ! (plus any closing quote that follows), never leaving a stray quote."""
    out, cur = [], ""
    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        cur += ch
        if ch in "।?!":
            j = i + 1
            while j < n and line[j] in '"”’':
                cur += line[j]
                j += 1
            if j >= n or line[j].isspace():
                if cur.strip().strip('"”’').strip():
                    out.append(cur.strip())
                cur = ""
            i = j
            continue
        i += 1
    if cur.strip().strip('"”’').strip():
        out.append(cur.strip())
    return out


def split_clauses(sentence):
    """Split on , ; and on the sentence terminator so a merged span can be shared out."""
    parts, cur = [], ""
    for ch in sentence:
        cur += ch
        if ch in ",;।?!":
            parts.append(cur.strip())
            cur = ""
    if cur.strip():
        parts.append(cur.strip())
    return [p for p in parts if p.strip('"”’ ').strip()]


def parse_script(path):
    """Return list of sentences: {chapter, text, clauses:[{text, aks}]}"""
    blocks = [b for b in open(path, encoding="utf-8").read().strip().split("\n\n") if b.strip()]
    sents = []
    for ci, block in enumerate(blocks):
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            for part in split_sentences(line):
                clauses = [{"text": cl, "aks": aksharas(cl)} for cl in split_clauses(part)]
                sents.append({"chapter": ci, "text": part, "clauses": clauses})
    return sents


def dtw(O, E, lam):
    n, m = len(O), len(E)
    D = np.full((n + 1, m + 1), np.inf)
    B = np.zeros((n + 1, m + 1), dtype=np.int8)
    D[0, 0] = 0.0
    for i in range(1, n + 1):
        D[i, 0] = D[i - 1, 0] + O[i - 1] + lam
        B[i, 0] = 1
    for j in range(1, m + 1):
        D[0, j] = D[0, j - 1] + E[j - 1] + lam
        B[0, j] = 2
    for i in range(1, n + 1):
        oi = O[i - 1]
        Di = D[i - 1]
        for j in range(1, m + 1):
            ej = E[j - 1]
            a = Di[j - 1] + abs(oi - ej)
            b = Di[j] + oi + lam
            c = D[i, j - 1] + ej + lam
            if a <= b and a <= c:
                D[i, j] = a
                B[i, j] = 0
            elif b <= c:
                D[i, j] = b
                B[i, j] = 1
            else:
                D[i, j] = c
                B[i, j] = 2
    i, j, path = n, m, []
    while i > 0 or j > 0:
        st = B[i, j]
        if st == 0:
            path.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif st == 1:
            path.append((i - 1, None))
            i -= 1
        else:
            path.append((None, j - 1))
            j -= 1
    path.reverse()
    return D[n, m], path


def main(audio, script, out_json):
    x, sr = load_audio(audio)
    segs = speech_segments(x, sr)
    O = np.array([b - a for a, b in segs])
    sents = parse_script(script)
    clauses = []
    for si, s in enumerate(sents):
        for c in s["clauses"]:
            clauses.append((si, c["aks"]))
    A = np.array([a for _, a in clauses], dtype=float)

    best = (np.inf, None, None, None)
    for a in np.linspace(0.085, 0.150, 14):
        for b in np.linspace(0.0, 0.35, 8):
            E = A * a + b
            cost, path = dtw(O, E, 0.04)
            if cost < best[0]:
                best = (cost, a, b, path)
    cost, a, b, path = best
    E = A * a + b

    # ---- turn the DTW path into clause timings --------------------------------
    # A group = one matched (segment, clause) pair plus the clauses the TTS merged
    # into it and any extra segments (comma pauses, breaths) that follow it.
    groups = []
    for i, j in path:
        if i is not None and j is not None:
            groups.append({"segs": [i], "clauses": [j]})
        elif i is None and j is not None:
            if groups:
                groups[-1]["clauses"].append(j)
            else:
                groups.append({"segs": [], "clauses": [j]})
        elif i is not None and j is None:
            if groups:
                groups[-1]["segs"].append(i)
            else:
                groups.append({"segs": [i], "clauses": []})
    for g in groups:
        if not g["segs"]:
            g["t0"], g["t1"] = None, None
        else:
            g["t0"] = segs[min(g["segs"])][0]
            g["t1"] = segs[max(g["segs"])][1]
    # groups without audio (leading merges) inherit the next group's span
    nxt = None
    for g in reversed(groups):
        if g["t0"] is None:
            g["t0"], g["t1"] = (nxt["t0"], nxt["t1"]) if nxt else (0.0, 0.0)
        else:
            nxt = g
    # share each group's span between its clauses in proportion to aksharas
    cl_time = {}
    for g in groups:
        tot = sum(A[j] for j in g["clauses"]) or 1.0
        t = g["t0"]
        span = g["t1"] - g["t0"]
        for j in g["clauses"]:
            d = span * (A[j] / tot)
            cl_time[j] = (t, t + d)
            t += d

    out = []
    for si, s in enumerate(sents):
        idxs = [j for j, (sj, _) in enumerate(clauses) if sj == si]
        cl = [{"text": clauses[j][1] and s["clauses"][k]["text"], "start": round(cl_time[j][0], 3),
               "end": round(cl_time[j][1], 3)} for k, j in enumerate(idxs)]
        out.append({
            "idx": si,
            "chapter": s["chapter"],
            "text": s["text"],
            "start": round(min(c["start"] for c in cl), 3),
            "end": round(max(c["end"] for c in cl), 3),
            "clauses": cl,
        })

    # diagnostics
    one2one = sum(1 for i, j in path if i is not None and j is not None)
    extra_seg = sum(1 for i, j in path if i is not None and j is None)
    merged = sum(1 for i, j in path if i is None and j is not None)
    resid = [abs(O[i] - E[j]) for i, j in path if i is not None and j is not None]
    resid = np.array(resid)
    print(f"segments={len(segs)} speech={O.sum():.1f}s | sentences={len(sents)} clauses={len(clauses)} aksharas={int(A.sum())}")
    print(f"fit: a={a:.4f} b={b:.3f} cost={cost:.1f} | 1:1={one2one} extra_segments={extra_seg} merged_clauses={merged}")
    print(f"residual |O-E|: mean={resid.mean():.3f}s median={np.median(resid):.3f}s p90={np.percentile(resid,90):.3f}s max={resid.max():.2f}s")
    json.dump({"audio": audio, "script": script, "a": a, "b": b, "cost": cost, "sentences": out},
              open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
