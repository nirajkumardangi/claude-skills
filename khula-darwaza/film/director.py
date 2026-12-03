"""Director: keyframed actors, camera, sets, effects and per-frame composition."""
import bisect
import json
import math
import os

import horror_engine as he
from horror_engine import cairo, hex_rgba

import inserts as I
import sets as S
import timeline as TL
from common import (TAU, draw_bag, draw_bike, draw_glass, draw_iron_box, draw_stool, rect, text)

VW, VH, FPS = 1920, 1080, 30
NUMERIC = {"x", "y", "scale", "zoom", "alpha", "rot"}
ACTOR_DEFAULTS = dict(scale=1.35, mouth="auto", visible=True, facing="right", posture="standing",
                      pose="idle", prop="none", emotion="neutral", layer="back", tremble=0.0,
                      back_view=False, eyes_closed=False, sweat=False, tears=False, red_eyes=False,
                      cast_shadow=True, on_stairs=False, floor_dy=0.0)


def ease(u):
    return he.ease_in_out(u)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Track:
    """Keyframe track. Numeric attributes interpolate between the surrounding keys that define them;
    every other attribute switches at its key time."""

    def __init__(self, default=None):
        self.keys = []
        self.default = dict(default or {})

    def at(self, t, **attrs):
        self.keys.append((float(t), attrs))
        return self

    def _sorted(self):
        return sorted(self.keys, key=lambda k: k[0])

    def eval(self, t):
        """Evaluate a smooth keyframe track and return pose, velocity, acceleration and gait phase."""
        keys = self._sorted()
        state = dict(self.default)
        prev_pose = state.get("pose")
        cur_pose = prev_pose
        pose_change_t = None
        for key_t, d in keys:
            if key_t <= t + 1e-9:
                if "pose" in d and d["pose"] != cur_pose:
                    prev_pose, cur_pose, pose_change_t = cur_pose, d["pose"], key_t
                for k, v in d.items():
                    if not _is_num(v):
                        state[k] = v
        if pose_change_t is not None and prev_pose and prev_pose != cur_pose:
            state["_prev_pose"] = prev_pose
            state["_pose_blend"] = max(0.0, min(1.0, (t - pose_change_t) / 0.24))
        else:
            state["_prev_pose"] = None
            state["_pose_blend"] = 1.0

        names = {k for _, d in keys for k, v in d.items() if _is_num(v)}
        spans = {}
        for name in names:
            pairs = [(kt, d[name]) for kt, d in keys if name in d and _is_num(d[name])]
            before = next((p for p in reversed(pairs) if p[0] <= t + 1e-9), None)
            after = next((p for p in pairs if p[0] > t + 1e-9), None)
            if before is None and after is None:
                continue
            if before is None:
                state[name] = after[1]
                spans[name] = (None, after)
            elif after is None:
                state[name] = before[1]
                spans[name] = (before, None)
            else:
                dt = max(1e-6, after[0] - before[0])
                u = max(0.0, min(1.0, (t - before[0]) / dt))
                sm = ease(u)
                state[name] = before[1] + (after[1] - before[1]) * sm
                spans[name] = (before, after)

        def _derivatives(name):
            pair = spans.get(name)
            if not pair or pair[0] is None or pair[1] is None:
                return 0.0, 0.0
            p0, p1 = pair
            dt = max(1e-6, p1[0] - p0[0])
            u = (t - p0[0]) / dt
            if not 0.0 < u < 1.0:
                return 0.0, 0.0
            delta = p1[1] - p0[1]
            # The same cubic smoothstep used for position gives continuous zero-velocity endpoints.
            return delta * (6.0 * u * (1.0 - u)) / dt, delta * (6.0 - 12.0 * u) / (dt * dt)

        vx, ax = _derivatives("x")
        vy, ay = _derivatives("y")
        state["vx"], state["vy"], state["ax"], state["ay"] = vx, vy, ax, ay

        # Integrate absolute travel only through explicitly walking/running spans; stops preserve phase.
        x_keys = [(kt, d["x"]) for kt, d in keys if "x" in d and _is_num(d["x"])]
        def _posture_at(at):
            value = self.default.get("posture", "standing")
            for kt, d in keys:
                if kt <= at + 1e-9 and "posture" in d:
                    value = d["posture"]
                elif kt > at:
                    break
            return value
        walk_distance = 0.0
        for (ta, xa), (tb, xb) in zip(x_keys, x_keys[1:]):
            if ta >= t or _posture_at(ta + 1e-7) not in ("walking", "running"):
                continue
            u = 1.0 if t >= tb else max(0.0, min(1.0, (t - ta) / max(1e-6, tb - ta)))
            walk_distance += abs(xb - xa) * ease(u)
        state["walk_distance"] = walk_distance

        # A short inertial settle follows a walk/run stop; sign is local-forward for the rig.
        facing_sign = -1.0 if state.get("facing") == "left" else 1.0
        stop_settle = 0.0
        posture_before = self.default.get("posture", "standing")
        for key_t, d in keys:
            if key_t <= t and "posture" in d:
                if posture_before in ("walking", "running") and d["posture"] not in ("walking", "running"):
                    dt = t - key_t
                    if 0.0 <= dt < 0.85:
                        # The first beat carries momentum forward, followed by a damped counter-settle.
                        prior_x = [(xt, xv) for xt, xv in x_keys if xt <= key_t + 1e-9]
                        direction = 1.0
                        if len(prior_x) >= 2:
                            direction = 1.0 if prior_x[-1][1] >= prior_x[-2][1] else -1.0
                        stop_settle = direction * facing_sign * math.exp(-dt / 0.34) * math.sin(dt * math.tau / 0.48)
                posture_before = d["posture"]
        state["stop_settle"] = stop_settle

        # Smooth 2.5D turn: horizontal foreshortening passes through a narrow profile, not a hard mirror pop.
        if "turn_scale" not in names:
            current_facing = self.default.get("facing", "right")
            turn_scale = -1.0 if current_facing == "left" else 1.0
            for key_t, d in keys:
                if "facing" in d:
                    next_facing = d["facing"]
                    if next_facing != current_facing:
                        start = key_t - 0.18
                        u = max(0.0, min(1.0, (t - start) / 0.36))
                        if 0.0 < u < 1.0:
                            a = -1.0 if current_facing == "left" else 1.0
                            b = -1.0 if next_facing == "left" else 1.0
                            turn_scale = a + (b - a) * ease(u)
                        elif t >= key_t + 0.18:
                            turn_scale = -1.0 if next_facing == "left" else 1.0
                        elif t < start:
                            pass
                    current_facing = next_facing
            state["turn_scale"] = turn_scale

        return state

    def walk(self, t0, t1, x, y=None, pose=None, end_posture="standing", facing=None, **extra):
        """Walk from wherever the actor is at t0 to x (and y) by t1."""
        cur = self.eval(t0)
        x0, y0 = cur.get("x"), cur.get("y")
        f = facing or ("right" if x >= x0 else "left")
        hold = dict(x=x0, posture="walking", facing=f)
        if y0 is not None:
            hold["y"] = y0
        if pose is not None:
            hold["pose"] = pose
        hold.update(extra)
        self.at(t0, **hold)
        end = dict(x=x, posture=end_posture)
        if y is not None:
            end["y"] = y
        self.at(t1, **end)
        return self


def build_mouth_states(frames):
    """Map the RMS envelope to closed/half/open with local normalisation + hysteresis."""
    import numpy as np
    amp = np.array([f["amp"] for f in frames], dtype=np.float32)
    pad = np.pad(amp, 45, mode="edge")
    peak = np.max(np.lib.stride_tricks.sliding_window_view(pad, 91), axis=1)
    rel = amp / np.maximum(peak, 1e-3)
    raw = [0 if (a < 0.02 or r < 0.24) else (1 if r < 0.56 else 2) for a, r in zip(amp, rel)]
    out = []
    for i, v in enumerate(raw):
        if i == 0:
            out.append(v)
            continue
        prev = out[-1]
        if v > prev:
            out.append(v if (i + 1 < len(raw) and raw[i + 1] >= v) else prev)
        else:
            out.append(v)
    return out


_MOUTH = ("closed", "half", "open")
_VIS_VOWELS = {
    "अ": "eh", "आ": "aa", "इ": "ee", "ई": "ee", "उ": "oh", "ऊ": "oh",
    "ऋ": "ee", "ए": "eh", "ऐ": "eh", "ओ": "oh", "औ": "oh",
    "ा": "aa", "ि": "ee", "ी": "ee", "ु": "oh", "ू": "oh", "ृ": "ee",
    "े": "eh", "ै": "eh", "ो": "oh", "ौ": "oh", "ॅ": "eh", "ॉ": "oh",
}
_BILABIALS = set("पफबभम")
_DEV_CONSONANTS = set(chr(c) for c in range(0x0915, 0x093A))
_VIRAMA = "\u094d"


def _script_viseme_tokens(text):
    """Approximate Hindi grapheme-to-mouth classes when the RMS track has no phoneme labels."""
    tokens = []
    i = 0
    text = str(text or "")
    while i < len(text):
        ch = text[i]
        if ch.isspace() or ch in "।,;:!?—–-\"'“”‘’()[]{}":
            if ch in "।,;:!?":
                tokens.append(("closed", 0.4))
            i += 1
            continue
        if ch in _DEV_CONSONANTS:
            base = ch
            i += 1
            # Treat conjunct consonants as one visible beat, then use any following matra for vowel shape.
            while i < len(text) and text[i] == _VIRAMA:
                i += 1
                if i < len(text) and text[i] in _DEV_CONSONANTS:
                    i += 1
            vowel = "eh"
            if i < len(text) and text[i] in _VIS_VOWELS and ord(text[i]) in range(0x093E, 0x094D):
                vowel = _VIS_VOWELS[text[i]]
                i += 1
            label = "mbp" if base in _BILABIALS else vowel
            tokens.append((label, 1.0 if vowel in ("aa", "oh") else 0.78))
            continue
        if ch in _VIS_VOWELS:
            tokens.append((_VIS_VOWELS[ch], 0.9 if _VIS_VOWELS[ch] in ("aa", "oh") else 0.72))
        elif ch.isalpha():
            low = ch.lower()
            tokens.append(({"a": "aa", "e": "eh", "i": "ee", "o": "oh", "u": "oh"}.get(low, "eh"), 0.75))
        i += 1
    return tokens or [("closed", 1.0)]


def build_text_visemes(sentences, frame_count, fps=FPS):
    """Distribute six viseme labels over aligned clause spans using the Hindi script's syllable order."""
    out = ["closed"] * frame_count
    for sentence in sentences:
        clauses = sentence.get("clauses") or [{"text": sentence.get("text", ""),
                                                "start": sentence.get("start", 0.0),
                                                "end": sentence.get("end", 0.0)}]
        for clause in clauses:
            a, b = float(clause.get("start", 0.0)), float(clause.get("end", 0.0))
            if b <= a:
                continue
            tokens = _script_viseme_tokens(clause.get("text", ""))
            weights = [max(0.2, w) for _, w in tokens]
            total = sum(weights)
            first = max(0, int(math.floor(a * fps)))
            last = min(frame_count, int(math.ceil(b * fps)))
            for fi in range(first, last):
                u = max(0.0, min(0.999999, ((fi / fps) - a) / (b - a)))
                target = u * total
                accum = 0.0
                for (label, _), weight in zip(tokens, weights):
                    accum += weight
                    if target < accum:
                        out[fi] = label
                        break
    return out


def build_lipsync_channels(frames, text_visemes):
    """Smooth the source RMS into a continuous jaw envelope and combine it with text-derived visemes."""
    raw = [max(0.0, min(1.0, float(f.get("amp", 0.0)))) for f in frames]
    channels = []
    env = 0.0
    for i, value in enumerate(raw):
        left = raw[max(0, i - 1)]
        right = raw[min(len(raw) - 1, i + 1)] if raw else value
        target = (left + 2.0 * value + right) * 0.25
        coeff = 0.78 if target > env else 0.46
        env += (target - env) * coeff
        viseme = text_visemes[i] if i < len(text_visemes) else "closed"
        if env < 0.035:
            viseme = "closed"
        channels.append({"amp": max(0.0, min(1.0, env)), "viseme": viseme})
    return channels


class Shot:
    def __init__(self, film, t0, t1, set=None, insert=None, cam=None, actors=None, fx=None, props=None,
                 args=None, draw=None, vehicles=None, name=""):
        self.film = film
        self.t0, self.t1 = float(t0), float(t1)
        self.set, self.insert = set, insert
        self.name = name
        self.fx = list(fx or [])
        self.props = list(props or [])
        self.draw = draw
        self.cam = Track(default=dict(x=960.0, y=540.0, zoom=1.0))
        for k in (cam or []):
            self.cam.at(k[0], x=float(k[1]), y=float(k[2]), zoom=float(k[3]))
        self.actors = {}
        for name_, keys in (actors or {}).items():
            if isinstance(keys, Track):
                if keys.default.get("y") is None and set is not None:
                    keys.default["y"] = float(S.SETS[set]["floor"])
                if keys.default.get("x") is None:
                    keys.default["x"] = 960.0      # riders are positioned by their vehicle
                self.actors[name_] = keys
                continue
            d = dict(ACTOR_DEFAULTS)
            d.update(dict(film.cast[name_]))
            if d.get("x") is None:
                d["x"] = 960.0
            tr = Track(default=d)
            for k in keys:
                if isinstance(k, Track):
                    tr.keys.extend(k.keys)
                else:
                    tr.at(k[0], **k[1])
            self.actors[name_] = tr
        self.alt = []
        self.chapter = None
        self.args = {}
        for k, v in (args or {}).items():
            if isinstance(v, Track):
                self.args[k] = v
            elif isinstance(v, (list, tuple)) and v and isinstance(v[0], (list, tuple)):
                tr = Track(default={k: v[0][1]})
                for tt, val in v:
                    tr.at(tt, **{k: val})
                self.args[k] = tr
            else:
                self.args[k] = v
        self.vehicles = []
        for v in (vehicles or []):
            d = dict(x=0.0, y=960.0, scale=1.5, light=0.0, exhaust=0.0, visible=True, body="#B23A2E",
                     facing="right", rider=None)
            d.update(v)
            tr = Track(default=d)
            for k in v.get("keys", []):
                tr.at(k[0], **k[1])
            self.vehicles.append(tr)

    def arg_values(self, T):
        return {k: (v.eval(T)[k] if isinstance(v, Track) else v) for k, v in self.args.items()}


class Film:
    def __init__(self, timing_path, lipsync_path, cast, speakers, speak_from=None):
        data = json.load(open(timing_path, encoding="utf-8"))
        self.sent = data["sentences"]
        self.starts = [s["start"] for s in self.sent]
        raw_frames = json.load(open(lipsync_path, encoding="utf-8"))["frames"]
        text_visemes = build_text_visemes(self.sent, len(raw_frames), FPS)
        self.lips = build_lipsync_channels(raw_frames, text_visemes)
        self.cast = cast
        self.speakers = speakers
        self.speak_from = dict(speak_from or {})      # sentence -> index of the clause where the quote starts
        self.shots = []
        self.tl = TL.build(self.sent)
        self._vig = None
        self._current_set = None
        # Style B (lineless flat-vector) is opt-in via KHULA_STYLE=B; captions are unaffected.
        import style as _style
        _style.apply(he, __import__("common"))
        # Shadow-Noir draws its own subtitles from the same caption cues.
        if getattr(he, "NOIR", None) and "captions" not in he.NOIR:
            import noir as _noir
            he.NOIR["captions"] = _noir.CaptionTrack.from_timing(timing_path)
        self._cam = he.Camera2D(view_w=VW, view_h=VH, stage_w=S.W, stage_h=S.H)

    # ---- script-time helpers ---------------------------------------------------------------
    def s(self, i):
        return self.sent[i]["start"]

    def e(self, i):
        return self.sent[i]["end"]

    def m(self, i):
        return 0.5 * (self.sent[i]["start"] + self.sent[i]["end"])

    def gap(self, i):
        """Midpoint of the silence between sentence i and i+1."""
        return 0.5 * (self.sent[i]["end"] + self.sent[i + 1]["start"])

    def chapter_range(self, k):
        return self.tl["chapters"][k]

    def shot(self, i0, i1, switch=None, **kw):
        """Shot covering sentences i0..i1 (cuts fall in the silences between sentences).
        switch=[(t, {overrides})] cuts to a variant of the shot at time t (mid-sentence cuts)."""
        ch = self.sent[i0]["chapter"]
        cs, ce = self.tl["chapters"][ch]
        t0 = cs if i0 == 0 or self.sent[i0 - 1]["chapter"] != ch else self.gap(i0 - 1)
        last = i1 == len(self.sent) - 1 or self.sent[i1 + 1]["chapter"] != ch
        t1 = ce + TL.tail(self.tl["chapters"], ch) if last else self.gap(i1)
        self._current_set = kw.get("set")
        sh = Shot(self, t0, t1, **kw)
        sh.chapter = ch
        self.shots.append(sh)
        for t_sw, kw2 in (switch or []):
            merged = dict(kw)
            merged.update(kw2)
            self._current_set = merged.get("set")
            alt = Shot(self, t_sw, t1, **merged)
            alt.name = merged.get("name", sh.name)
            sh.alt.append((float(t_sw), alt))
        return sh

    def finalize(self):
        self.shots.sort(key=lambda s: s.t0)
        for a, b in zip(self.shots, self.shots[1:]):
            assert a.t1 <= b.t0 + 1e-6, f"overlapping shots: {a.name} [{a.t0:.2f},{a.t1:.2f}] vs {b.name} [{b.t0:.2f},{b.t1:.2f}]"
        cs = [s.t0 for s in self.shots]
        assert cs, "no shots"
        if self.shots[0].chapter == 0:
            assert cs[0] <= 1e-6, "first shot must start at 0"
        for a, b in zip(self.shots, self.shots[1:]):
            if a.chapter != b.chapter:
                assert 0.0 <= b.t0 - a.t1 < TL.CARD_DUR, f"chapter gap before {b.name}: {a.t1:.3f} -> {b.t0:.3f}"
                continue
            assert abs(a.t1 - b.t0) < 1e-6, f"gap before shot {b.name}: {a.t1:.3f} -> {b.t0:.3f}"
        return self

    def shot_at(self, t):
        i = bisect.bisect_right([s.t0 for s in self.shots], t + 1e-9) - 1
        i = max(0, min(i, len(self.shots) - 1))
        sh = self.shots[i]
        for t_sw, alt in sh.alt:
            if t >= t_sw - 1e-9:
                sh = alt
        return sh

    def sentence_at(self, t):
        i = bisect.bisect_right(self.starts, t + 1e-9) - 1
        return i if i >= 0 else 0

    def _lip_sample(self, t):
        idx = max(0, min(len(self.lips) - 1, int(round(t * FPS)))) if self.lips else -1
        return self.lips[idx] if idx >= 0 else {"amp": 0.0, "viseme": "closed"}

    def mouth(self, t):
        amp = self._lip_sample(t)["amp"]
        return "closed" if amp < 0.08 else ("half" if amp < 0.38 else "open")

    # ---- drawing ---------------------------------------------------------------------------
    def vignette(self, ctx):
        if self._vig is None:
            self._vig = cairo.ImageSurface(cairo.FORMAT_ARGB32, VW, VH)
            he.draw_vignette(cairo.Context(self._vig), VW, VH, strength=0.66)
        ctx.set_source_surface(self._vig, 0, 0)
        ctx.paint()

    def _actor_state(self, shot, name, t):
        st = shot.actors[name].eval(t)
        if st.get("x") is None or st.get("y") is None:
            raise ValueError(f"actor '{name}' in shot '{shot.name}' has no x/y: x={st.get('x')} y={st.get('y')}")
        scale = max(0.01, float(st.get("scale", 1.0)))
        if st.get("on_stairs"):
            st["y"] = S.stair_y(st["x"]) + 14 + st.get("floor_dy", 0.0)
            st["vy"] = (S.stair_y(st["x"] + 0.5) - S.stair_y(st["x"] - 0.5)) * st.get("vx", 0.0)
        if st.get("posture") == "walking" and abs(st.get("vx", 0.0)) / scale >= 155.0:
            st["posture"] = "running"
        stride = 82.0 if st.get("posture") == "running" else 70.0
        st["walk_phase"] = math.tau * st.get("walk_distance", 0.0) / (scale * stride)
        facing_sign = -1.0 if st.get("facing") == "left" else 1.0
        st["move_sign"] = 1.0 if st.get("vx", 0.0) * facing_sign >= 0.0 else -1.0
        return st

    def _speaker_window(self, sentence_idx, name):
        if self.speakers.get(sentence_idx) != name:
            return None
        sentence = self.sent[sentence_idx]
        start = float(sentence["start"])
        if sentence_idx in self.speak_from:
            clause_idx = self.speak_from[sentence_idx]
            clauses = sentence.get("clauses", [])
            if 0 <= clause_idx < len(clauses):
                start = float(clauses[clause_idx]["start"])
        return start, float(sentence["end"])

    def _speech_for(self, name, st, t_script, shot):
        manual = st.get("mouth", "auto")
        if manual != "auto":
            amount = {"closed": 0.0, "mbp": 0.0, "half": 0.34, "ee": 0.28,
                      "eh": 0.48, "oh": 0.58, "aa": 0.86, "open": 0.82}.get(manual, 0.0)
            return dict(mouth_state="closed" if amount < 0.1 else ("half" if amount < 0.4 else "open"),
                        mouth_open=amount, speech_amp=0.0, viseme=manual if manual in ("closed", "mbp", "ee", "eh", "aa", "oh") else "auto",
                        is_speaking=False, listener_react=0.0)

        si = self.sentence_at(t_script)
        win = self._speaker_window(si, name)
        if win and win[0] - 0.03 <= t_script <= win[1] + 0.025:
            start, end = win
            sample = self._lip_sample(t_script)
            attack = ease(max(0.0, min(1.0, (t_script - start) / 0.065)) )
            release = ease(max(0.0, min(1.0, (end - t_script) / 0.075)) )
            amp = sample["amp"] * min(attack, release)
            viseme = sample["viseme"] if amp >= 0.035 else "closed"
            if viseme in ("closed", "mbp"):
                mouth_open = min(0.08, amp * 0.40)
            else:
                mouth_open = amp
            return dict(mouth_state="closed" if amp < 0.08 else ("half" if amp < 0.38 else "open"),
                        mouth_open=mouth_open, speech_amp=amp, viseme=viseme,
                        is_speaking=(start <= t_script <= end), listener_react=0.0)

        listener = 0.0
        if len(shot.actors) > 1:
            for other in shot.actors:
                if other == name:
                    continue
                other_win = self._speaker_window(si, other)
                if other_win and other_win[0] - 0.03 <= t_script <= other_win[1] + 0.025:
                    phrase_phase = (t_script - other_win[0]) / max(0.08, other_win[1] - other_win[0])
                    listener = 0.28 + 0.25 * (0.5 + 0.5 * math.sin(math.pi * phrase_phase))
                    break
        return dict(mouth_state="closed", mouth_open=0.0, speech_amp=0.0, viseme="closed",
                    is_speaking=False, listener_react=listener)

    def _mouth_for(self, name, st, t_script):
        """Compatibility helper for callers that only need a coarse mouth label."""
        return self._speech_for(name, st, t_script, type("ShotActors", (), {"actors": {name: None}})())["mouth_state"]

    def to_screen(self, shot, t, x, y):
        """Stage coordinates -> screen coordinates for the shot's camera at script time t."""
        c = shot.cam.eval(t)
        cam = self._cam
        cam.x, cam.y, cam.zoom = c["x"], c["y"], c["zoom"]
        cam.clamp()
        return ((x - cam.x) * cam.zoom + VW / 2, (y - cam.y) * cam.zoom + VH / 2)

    def _draw_actor(self, ctx, shot, name, t_script):
        st = self._actor_state(shot, name, t_script)
        if not st.get("visible", True):
            return
        speech = self._speech_for(name, st, t_script, shot)
        dna = {k: v for k, v in self.cast[name].items() if k not in ACTOR_DEFAULTS}
        he.draw_full_body_puppet_34(
            ctx, st["x"], st["y"], scale=st["scale"], t=t_script,
            facing=st["facing"], turn_scale=st.get("turn_scale"), posture=st["posture"],
            pose=st["pose"], prop=st["prop"], mouth_state=speech["mouth_state"],
            mouth_open=speech["mouth_open"], speech_amp=speech["speech_amp"],
            viseme=speech["viseme"], is_speaking=speech["is_speaking"],
            listener_react=speech["listener_react"], emotion=st["emotion"],
            walk_phase=st["walk_phase"], move_sign=st["move_sign"],
            vx=st.get("vx", 0.0), vy=st.get("vy", 0.0), ax=st.get("ax", 0.0), ay=st.get("ay", 0.0),
            stop_settle=st.get("stop_settle", 0.0), head_pitch=st.get("head_pitch", 0.0),
            head_tilt=st.get("head_tilt", 0.0), back_view=st["back_view"],
            eyes_closed=st["eyes_closed"], tremble=st["tremble"], sweat=st["sweat"], tears=st["tears"],
            red_eyes=st["red_eyes"], cast_shadow=st["cast_shadow"],
            prev_pose=st.get("_prev_pose"), pose_blend=st.get("_pose_blend", 1.0), **dna)

    def _draw_props(self, ctx, shot, t, front):
        for p in shot.props:
            if p.get("front", False) != front:
                continue
            if not (p.get("t0", -1e9) <= t < p.get("t1", 1e9)):
                continue

            def val(k, default=None):
                v = p.get(k, default)
                return v.eval(t)[k] if isinstance(v, Track) else v
            def motion(k):
                v = p.get(k)
                return v.eval(t) if isinstance(v, Track) else {}
            x, y, sc = val("x", 0.0), val("y", 0.0), val("scale", 1.0)
            x_motion = motion("x")
            vx, ax = x_motion.get("vx", 0.0), x_motion.get("ax", 0.0)
            rot = float(val("rot", 0.0) or 0.0)
            drop = p.get("drop")
            if drop:
                y_from, dur = drop
                t0 = float(p.get("t0", t))
                elapsed = max(0.0, t - t0)
                u = max(0.0, min(1.0, elapsed / max(1e-4, dur)))
                target_y = y
                if u < 1.0:
                    y = y_from + (target_y - y_from) * (u * u)
                else:
                    settle_t = elapsed - dur
                    # A small damped rebound absorbs impact instead of freezing the bag at first contact.
                    y = target_y - 9.0 * math.exp(-settle_t * 8.5) * abs(math.sin(settle_t * 11.0))
                    rot += 0.12 * math.exp(-settle_t * 7.0) * math.sin(settle_t * 10.5)
            if p["type"] == "bag":
                rot += max(-0.24, min(0.24, -vx / 2800.0 - ax / 4200.0))
            kind = p["type"]
            if kind == "bag":
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(rot)
                draw_bag(ctx, 0.0, 0.0, scale=sc, color=p.get("color", "#E4572E"))
                ctx.restore()
            elif kind == "bike":
                draw_bike(ctx, x, y, scale=sc, body=p.get("body", "#B23A2E"), t=t, light=val("light", 0.0),
                          facing=p.get("facing", "right"), exhaust=val("exhaust", 0.0))
            elif kind == "stool":
                draw_stool(ctx, x, y)
            elif kind == "box":
                draw_iron_box(ctx, x, y, scale=sc, open_=val("open", 0.0))
            elif kind == "glass":
                draw_glass(ctx, x, y, scale=sc, tea=val("tea", 1.0))
            elif kind == "lock":
                ctx.save()
                ctx.translate(x, y)
                ctx.scale(sc, sc)
                ctx.arc(0, -20, 17, math.pi, 0)
                ctx.set_source_rgba(*hex_rgba("#9AA3AD"))
                ctx.set_line_width(7.0)
                ctx.stroke()
                rect(ctx, -25, -20, 50, 42, "#C9A24A", 3.0)
                ctx.arc(0, -2, 5.5, 0, TAU)
                ctx.set_source_rgba(*hex_rgba("#2A1A10"))
                ctx.fill()
                rect(ctx, -2, -2, 4, 14, "#2A1A10", 0.0)
                ctx.restore()
            elif kind == "slip":
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(rot if rot else -0.2)
                rect(ctx, -24 * sc, -16 * sc, 48 * sc, 32 * sc, "#F1EBDD", 2.4)
                ctx.restore()

    def _draw_vehicle(self, ctx, v, t):
        st = v.eval(t)
        if not st.get("visible", True):
            return
        # Vehicle keyframes and their continuous exhaust/light animation share the script clock.
        draw_bike(ctx, st["x"], st["y"], scale=st["scale"], body=st["body"], t=t, light=st["light"],
                  facing=st["facing"], exhaust=st["exhaust"])

    def render_script(self, ctx, t, T=None):
        """Render keyed acting at script time t; T is reserved for continuous ambient set motion."""
        ambient_t = t if T is None else T
        shot = self.shot_at(t)
        ctx.save()
        ctx.set_source_rgba(0, 0, 0, 1)
        ctx.paint()
        # camera shake
        sx = sy = 0.0
        for fx in shot.fx:
            if fx[0] == "shake" and fx[1] <= t < fx[1] + fx[2]:
                dx, dy, _ = he.jumpscare_shake(t - fx[1], fx[2], fx[3])
                sx, sy = dx, dy
        args = shot.arg_values(t)
        noir = getattr(he, "NOIR", None)
        if shot.insert is not None:
            c = shot.cam.eval(t)
            ctx.translate(sx, sy)
            if abs(c["zoom"] - 1.0) > 1e-6 or abs(c["x"] - VW / 2) > 1e-6 or abs(c["y"] - VH / 2) > 1e-6:
                ctx.translate(VW / 2, VH / 2)
                ctx.scale(c["zoom"], c["zoom"])
                ctx.translate(-c["x"], -c["y"])
            shot.insert(ctx, t, **args)
            ctx.restore()
            self._fx(ctx, shot, t)
            if shot.draw:
                shot.draw(ctx, t, self)
            return
        cam = self._cam
        c = shot.cam.eval(t)
        cam.x, cam.y, cam.zoom, cam.shake_x, cam.shake_y = c["x"], c["y"], c["zoom"], sx, sy
        cam.apply(ctx)
        spec = S.SETS[shot.set]
        spec["draw"](ctx, ambient_t, **args)
        for v in shot.vehicles:
            if v.default.get("rider") is None:
                self._draw_vehicle(ctx, v, t)
        self._draw_props(ctx, shot, t, front=False)
        noir = getattr(he, "NOIR", None)
        if noir:
            # Grade the set before the cast is composited so rim-lit characters sit on
            # a midnight-navy plate rather than on the raw set colours.
            noir["grade"](ctx, VW, VH, t)
        order = sorted(shot.actors.keys(), key=lambda n: (self._actor_state(shot, n, t)["y"], n))
        riders = {v.default.get("rider"): v for v in shot.vehicles if v.default.get("rider")}
        for layer in ("back", "front"):
            for name in order:
                st = self._actor_state(shot, name, t)
                if st.get("layer", "back") != layer or not st.get("visible", True):
                    continue
                if name in riders and riders[name].eval(t).get("visible", True):
                    v = riders[name].eval(t)
                    self._draw_vehicle(ctx, riders[name], t)
                    B = v["scale"]
                    P = B * 0.78                      # scaled cleanly to motorcycle frame
                    sign = 1 if v["facing"] == "right" else -1
                    st = dict(st)
                    st["x"] = v["x"] - sign * 58 * B   # pelvis on saddle, boots on footpegs, hands on handlebars
                    st["y"] = v["y"] - 144 * B + 122 * P
                    st["facing"] = v["facing"]
                    st["turn_scale"] = v.get("turn_scale", -1.0 if v["facing"] == "left" else 1.0)
                    st["vx"], st["vy"] = v.get("vx", 0.0), v.get("vy", 0.0)
                    st["ax"], st["ay"] = v.get("ax", 0.0), v.get("ay", 0.0)
                    st["cast_shadow"] = False
                    r_pose = "riding" if st["pose"] in ("idle", "reach") else st["pose"]
                    speech = self._speech_for(name, st, t, shot)
                    dna = {k: val for k, val in self.cast[name].items() if k not in ACTOR_DEFAULTS}
                    he.draw_full_body_puppet_34(
                        ctx, st["x"], st["y"], scale=P, t=t, facing=st["facing"],
                        turn_scale=st["turn_scale"], posture="sitting", pose=r_pose, prop=st["prop"],
                        mouth_state=speech["mouth_state"], mouth_open=speech["mouth_open"],
                        speech_amp=speech["speech_amp"], viseme=speech["viseme"],
                        is_speaking=speech["is_speaking"], listener_react=speech["listener_react"],
                        emotion=st["emotion"], walk_phase=0.0, vx=st["vx"], ax=st["ax"],
                        back_view=st["back_view"], eyes_closed=st["eyes_closed"], tremble=st["tremble"],
                        sweat=st["sweat"], tears=st["tears"], red_eyes=st["red_eyes"],
                        cast_shadow=False, prev_pose=st.get("_prev_pose"),
                        pose_blend=st.get("_pose_blend", 1.0), **dna)
                    continue
                self._draw_actor(ctx, shot, name, t)
            if layer == "back" and spec.get("front"):
                spec["front"](ctx, ambient_t, **args)
            if layer == "back":
                self._draw_props(ctx, shot, t, front=True)
        cam.restore(ctx)
        ctx.restore()
        self._fx(ctx, shot, t)
        if shot.draw:
            shot.draw(ctx, t, self)

    def _fx(self, ctx, shot, t):
        for fx in shot.fx:
            k = fx[0]
            if k == "flash":
                _, t0, dur, strength = fx
                if t0 <= t < t0 + dur:
                    u = (t - t0) / dur
                    ctx.set_source_rgba(0.92, 0.95, 1.0, strength * (1 - u) ** 2)
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
            elif k == "pulse":
                _, t0, dur, strength = fx
                if t0 <= t < t0 + dur:
                    a = strength * math.sin((t - t0) / dur * math.pi)
                    pat = cairo.RadialGradient(VW / 2, VH / 2, VH * 0.22, VW / 2, VH / 2, VW * 0.62)
                    pat.add_color_stop_rgba(0.0, 0.6, 0.0, 0.0, 0.0)
                    pat.add_color_stop_rgba(1.0, 0.78, 0.02, 0.05, a)
                    ctx.set_source(pat)
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
            elif k == "sepia":
                strength = fx[1]
                if len(fx) == 4:
                    strength = fx[3] if fx[1] <= t < fx[2] else 0.0
                if strength > 0.01:
                    ctx.set_source_rgba(*hex_rgba("#B5894C", 0.26 * strength))
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
                    ctx.set_line_width(1.6)
                    for i in range(4):
                        sx = (i * 437 + int(t * 14) * (17 + i * 9)) % VW
                        ctx.set_source_rgba(0.95, 0.88, 0.72, 0.22 * strength)
                        ctx.move_to(sx, 0)
                        ctx.line_to(sx + math.sin(t + i) * 2, VH)
                        ctx.stroke()
            elif k == "dark":
                ctx.set_source_rgba(0.0, 0.0, 0.02, fx[1])
                ctx.rectangle(0, 0, VW, VH)
                ctx.fill()
            elif k == "fade_in":
                a = 1.0 - ease(min(1.0, max(0.0, (t - shot.t0) / fx[1])))
                if a > 0.005:
                    ctx.set_source_rgba(0, 0, 0, a)
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
            elif k == "fade_out":
                a = ease(min(1.0, max(0.0, (t - (shot.t1 - fx[1])) / fx[1])))
                if a > 0.005:
                    ctx.set_source_rgba(0, 0, 0, a)
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
            elif k == "black":
                if fx[1] <= t < fx[2]:
                    ctx.set_source_rgba(0, 0, 0, 1)
                    ctx.rectangle(0, 0, VW, VH)
                    ctx.fill()
            elif k == "voice":
                _, t0, t1, vx, vy, col = fx
                if t0 <= t < t1 and shot.insert is None:
                    sx, sy = self.to_screen(shot, t, vx, vy)
                    for q in range(3):
                        ph = (t * 1.6 + q / 3.0) % 1.0
                        ctx.arc(sx, sy, 26 + ph * 110, -0.75, 0.75)
                        ctx.set_source_rgba(*hex_rgba(col, 0.55 * (1 - ph)))
                        ctx.set_line_width(5.0)
                        ctx.stroke()
                        ctx.new_sub_path()
                        ctx.arc(sx, sy, 26 + ph * 110, math.pi - 0.75, math.pi + 0.75)
                        ctx.set_source_rgba(*hex_rgba(col, 0.55 * (1 - ph)))
                        ctx.stroke()
            elif k == "knock":
                _, t0, t1, kx, ky = fx
                if t0 <= t < t1 and shot.insert is None:
                    sx, sy = self.to_screen(shot, t, kx, ky)
                    ph = ((t - t0) * 2.6) % 1.0
                    for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
                        r0, r1 = 30 + ph * 50, 62 + ph * 84
                        ctx.move_to(sx + math.sin(a) * r0, sy - math.cos(a) * r0)
                        ctx.line_to(sx + math.sin(a) * r1, sy - math.cos(a) * r1)
                    ctx.set_source_rgba(1.0, 0.85, 0.4, 0.85 * (1 - ph))
                    ctx.set_line_width(6.0)
                    ctx.stroke()
            elif k == "callout":
                # Floating callout labels disabled: visual storytelling & clean diegetic Hindi only
                pass
        noir = getattr(he, "NOIR", None)
        if noir:
            # Shadow-Noir atmosphere sits between the set and the frame edges: fog and
            # dust drift in the midground, the out-of-focus foreground layer overlaps
            # both, and grain + a hard navy vignette close the image.
            noir["fog"](ctx, VW, VH, t)
            noir["foreground"].draw(ctx, shot, t, VW, VH)
            noir["grain"](ctx, VW, VH, t)
            noir["vignette"](ctx, VW, VH)
            if noir.get("captions"):
                # Noir owns its subtitles: a dark strip, not the cutout_ink caption track.
                noir["captions"].draw(ctx, t, VW, VH)
        else:
            self.vignette(ctx)

    def render_video(self, ctx, T):
        """Render the final video frame at video time T (title, chapters, cards included)."""
        if T < TL.TITLE_DUR:
            I.card_title(ctx, T, TL.TITLE_DUR)
            return
        c = TL.card_of(self.tl, T)
        if c is not None:
            k, p = c
            prev, teaser, nxt = TL.CARD_TEXT[k]
            I.card_chapter(ctx, p, prev, teaser, nxt, T=T)
            return
        t = TL.script_time(self.tl, T)
        if t is None:
            ctx.set_source_rgba(0, 0, 0, 1)
            ctx.paint()
            return
        self.render_script(ctx, t, T=T)
