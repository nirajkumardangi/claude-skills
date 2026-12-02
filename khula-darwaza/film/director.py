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

    def eval(self, T):
        keys = self._sorted()
        state = dict(self.default)
        prev_pose = state.get("pose")
        cur_pose = prev_pose
        pose_change_t = None
        for t, d in keys:
            if t <= T + 1e-9:
                if "pose" in d and d["pose"] != cur_pose:
                    prev_pose = cur_pose
                    cur_pose = d["pose"]
                    pose_change_t = t
                for k, v in d.items():
                    if not _is_num(v):
                        state[k] = v
        if pose_change_t is not None and prev_pose and prev_pose != cur_pose:
            state["_prev_pose"] = prev_pose
            state["_pose_blend"] = max(0.0, min(1.0, (T - pose_change_t) / 0.24))
        else:
            state["_prev_pose"] = None
            state["_pose_blend"] = 1.0
        names = set()
        for t, d in keys:
            for k, v in d.items():
                if _is_num(v):
                    names.add(k)
        for k in names:
            prev = nxt = None
            for t, d in keys:
                if k in d and _is_num(d[k]):
                    if t <= T + 1e-9:
                        prev = (t, d[k])
                    elif nxt is None:
                        nxt = (t, d[k])
            if prev is None and nxt is None:
                continue
            if prev is None:
                state[k] = nxt[1]
            elif nxt is None:
                state[k] = prev[1]
            else:
                u = (T - prev[0]) / max(1e-6, nxt[0] - prev[0])
                state[k] = prev[1] + (nxt[1] - prev[1]) * ease(u)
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
        self.lips = build_mouth_states(json.load(open(lipsync_path, encoding="utf-8"))["frames"])
        self.cast = cast
        self.speakers = speakers
        self.speak_from = dict(speak_from or {})      # sentence -> index of the clause where the quote starts
        self.shots = []
        self.tl = TL.build(self.sent)
        self._vig = None
        self._current_set = None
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

    def mouth(self, t):
        idx = int(round(t * FPS))
        return _MOUTH[self.lips[idx]] if 0 <= idx < len(self.lips) else "closed"

    # ---- drawing ---------------------------------------------------------------------------
    def vignette(self, ctx):
        if self._vig is None:
            self._vig = cairo.ImageSurface(cairo.FORMAT_ARGB32, VW, VH)
            he.draw_vignette(cairo.Context(self._vig), VW, VH, strength=0.66)
        ctx.set_source_surface(self._vig, 0, 0)
        ctx.paint()

    def _actor_state(self, shot, name, T):
        st = shot.actors[name].eval(T)
        if st.get("x") is None or st.get("y") is None:
            raise ValueError(f"actor '{name}' in shot '{shot.name}' has no x/y: x={st.get('x')} y={st.get('y')}")
        if st.get("on_stairs"):
            st["y"] = S.stair_y(st["x"]) + 14 + st.get("floor_dy", 0.0)
        return st

    def _mouth_for(self, name, st, t_script):
        mouth = st.get("mouth", "auto")
        if mouth != "auto":
            return mouth
        si = self.sentence_at(t_script)
        s = self.sent[si]
        if self.speakers.get(si) == name:
            t0 = s["start"]
            if si in self.speak_from:
                t0 = s["clauses"][self.speak_from[si]]["start"]
            if t0 - 0.10 <= t_script <= s["end"] + 0.10:
                return self.mouth(t_script)
        return "closed"

    def to_screen(self, shot, t, x, y):
        """Stage coordinates -> screen coordinates for the shot's camera at script time t."""
        c = shot.cam.eval(t)
        cam = self._cam
        cam.x, cam.y, cam.zoom = c["x"], c["y"], c["zoom"]
        cam.clamp()
        return ((x - cam.x) * cam.zoom + VW / 2, (y - cam.y) * cam.zoom + VH / 2)

    def _draw_actor(self, ctx, shot, name, T, t_script):
        st = self._actor_state(shot, name, T)
        if not st.get("visible", True):
            return
        mouth = self._mouth_for(name, st, t_script)
        dna = {k: v for k, v in self.cast[name].items() if k not in ACTOR_DEFAULTS}
        he.draw_full_body_puppet_34(
            ctx, st["x"], st["y"], scale=st["scale"], t=T, facing=st["facing"], posture=st["posture"],
            pose=st["pose"], prop=st["prop"], mouth_state=mouth, emotion=st["emotion"],
            walk_phase=st["x"] / (st["scale"] * 26.0), back_view=st["back_view"],
            eyes_closed=st["eyes_closed"], tremble=st["tremble"], sweat=st["sweat"], tears=st["tears"],
            red_eyes=st["red_eyes"], cast_shadow=st["cast_shadow"],
            prev_pose=st.get("_prev_pose"), pose_blend=st.get("_pose_blend", 1.0), **dna)

    def _draw_props(self, ctx, shot, T, front):
        for p in shot.props:
            if p.get("front", False) != front:
                continue
            if not (p.get("t0", -1e9) <= T < p.get("t1", 1e9)):
                continue

            def val(k, default=None):
                v = p.get(k, default)
                return v.eval(T)[k] if isinstance(v, Track) else v
            x, y, sc = val("x", 0.0), val("y", 0.0), val("scale", 1.0)
            drop = p.get("drop")
            if drop:
                y_from, dur = drop
                u = max(0.0, min(1.0, (T - p.get("t0", T)) / dur))
                y = y_from + (y - y_from) * (u * u)
            kind = p["type"]
            if kind == "bag":
                draw_bag(ctx, x, y, scale=sc, color=p.get("color", "#E4572E"))
            elif kind == "bike":
                draw_bike(ctx, x, y, scale=sc, body=p.get("body", "#B23A2E"), t=T, light=val("light", 0.0),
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
                ctx.rotate(p.get("rot", -0.2))
                rect(ctx, -24 * sc, -16 * sc, 48 * sc, 32 * sc, "#F1EBDD", 2.4)
                ctx.restore()

    def _draw_vehicle(self, ctx, v, T):
        st = v.eval(T)
        if not st.get("visible", True):
            return
        draw_bike(ctx, st["x"], st["y"], scale=st["scale"], body=st["body"], t=T, light=st["light"],
                  facing=st["facing"], exhaust=st["exhaust"])

    def render_script(self, ctx, t, T=None):
        """Render the film at script time t (T = animation clock, defaults to t)."""
        T = t if T is None else T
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
        spec["draw"](ctx, T, **args)
        for v in shot.vehicles:
            if v.default.get("rider") is None:
                self._draw_vehicle(ctx, v, T)
        self._draw_props(ctx, shot, T, front=False)
        order = sorted(shot.actors.keys(), key=lambda n: (self._actor_state(shot, n, T)["y"], n))
        riders = {v.default.get("rider"): v for v in shot.vehicles if v.default.get("rider")}
        for layer in ("back", "front"):
            for name in order:
                st = self._actor_state(shot, name, T)
                if st.get("layer", "back") != layer or not st.get("visible", True):
                    continue
                if name in riders and riders[name].eval(T).get("visible", True):
                    v = riders[name].eval(T)
                    self._draw_vehicle(ctx, riders[name], T)
                    B = v["scale"]
                    P = B * 0.78                      # scaled cleanly to motorcycle frame
                    sign = 1 if v["facing"] == "right" else -1
                    st = dict(st)
                    st["x"] = v["x"] - sign * 58 * B   # pelvis on saddle, boots on footpegs, hands on handlebars
                    st["y"] = v["y"] - 144 * B + 122 * P
                    st["facing"] = v["facing"]
                    st["cast_shadow"] = False
                    r_pose = "riding" if st["pose"] in ("idle", "reach") else st["pose"]
                    mouth = self._mouth_for(name, st, t)
                    dna = {k: val for k, val in self.cast[name].items() if k not in ACTOR_DEFAULTS}
                    he.draw_full_body_puppet_34(
                        ctx, st["x"], st["y"], scale=P, t=T, facing=st["facing"], posture="sitting",
                        pose=r_pose, prop=st["prop"], mouth_state=mouth, emotion=st["emotion"],
                        walk_phase=0.0, back_view=st["back_view"], eyes_closed=st["eyes_closed"],
                        tremble=st["tremble"], sweat=st["sweat"], tears=st["tears"],
                        red_eyes=st["red_eyes"], cast_shadow=False, **dna)
                    continue
                self._draw_actor(ctx, shot, name, T, t)
            if layer == "back" and spec.get("front"):
                spec["front"](ctx, T, **args)
            if layer == "back":
                self._draw_props(ctx, shot, T, front=True)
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
