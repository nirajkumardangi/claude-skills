"""Shadow-Noir: dark 2.5D "Layered Shadow-Noir" look for KHULA DARWAZA.

Selected with ``KHULA_STYLE=noir``. It is an *overlay* style: the film's storyboards,
sets, timing, lip-sync, audio and captions are unchanged, and the noir layers are
composited around and over the normal 2D render. That keeps one story, one timeline,
several looks.

What the style does, in the order the pipeline applies it
--------------------------------------------------------
1. **Midground rim-lighting.** Character outlines are re-inked in diya amber instead
   of black, and every outline is also drawn once more as a soft additive halo. In
   noir the characters are *described* by their rim, not by a contour.
2. **Background grade.** The set is pushed toward midnight navy, crushed slightly at
   the toes of the value curve, and lifted a little in the warm range so lamplight
   still reads.
3. **Crimson accent.** Spectral/possessed beats glow crimson rather than amber.
   Horror words in the caption are red for the same reason.
4. **Atmosphere.** A slow drifting fog band, dust motes, an amber lamp bloom, a hard
   vignette, and fine film grain, all time-driven so they move even on a held shot.
5. **Foreground frame.** A near-black out-of-focus foreground layer (window bars,
   peepal branches, a door edge) slides with a slower parallax than the set, sold with
   a heavy blur. This is the layer that makes it read as 2.5D rather than flat.
6. **Caption strip.** A translucent dark strip with bold bottom-centre Hinglish text:
   white by default, amber for emphasised words, red for horror words. This replaces
   the burned-in caption track for this style only.

Palette
-------
    midnight navy   #070B14
    charcoal        #0D0D12
    diya amber      #FF9E3D
    crimson         #D90429
"""

import math
import os

import cairo

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY = (0.027, 0.043, 0.078)        # #070B14
CHARCOAL = (0.051, 0.051, 0.071)    # #0D0D12
AMBER = (1.0, 0.620, 0.239)         # #FF9E3D
CRIMSON = (0.851, 0.016, 0.161)     # #D90429

STYLE = (os.environ.get("KHULA_STYLE") or "B").strip().upper()
IS_NOIR = STYLE in ("NOIR", "SHADOW-NOIR", "SHADOW_NOIR", "N")

# Words that get crimson in the caption strip: things the audience should flinch at.
HORROR_WORDS = {
    "khun", "khoon", "bhoot", "pret", "aatma", "atma", "brahmarakshas", "munjya",
    "munja", "chudail", "shraap", "shaap", "maut", "mrityu", "kabristan",
    "shamshan", "kaala", "kala", "andhera", "darr", "dar", "cheekh", "chilla",
    "khoon", "laash", "laash", "rakht", "shaitan", "jinn", "nazar", "saya",
    "aakaar", "kafan", "murdah", "haddee", "haddi", "khopdi", "khopri",
}

# Words that get amber: the beat that carries the story forward.
EMPHASIS_WORDS = {
    "aman", "megha", "dadi", "maa", "papa", "guddu", "vivek", "ramu", "balwinder",
    "saleem", "mat", "nahi", "nahin", "mat", "abhi", "yahan", "wahan", "phir",
    "roz", "paanchvi", "paanch", "chhoti", "roti", "darwaza", "khidki", "raat",
}


def _rgba(hex_or_tuple, alpha=1.0):
    """#RRGGBB (or an (r,g,b) float tuple) -> cairo-ready (r,g,b,a)."""
    if isinstance(hex_or_tuple, str):
        h = hex_or_tuple.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    else:
        r, g, b = hex_or_tuple[:3]
    return (r, g, b, alpha)


# ---------------------------------------------------------------------------
# Character rim-lighting
# ---------------------------------------------------------------------------
def install_rim_ink(engine):
    """Re-ink character outlines in amber/crimson and add a soft rim halo.

    The engine funnels every character contour through ``_stroke_if_ink(ctx, on, lw)``.
    Replacing that one function re-lights the whole cast without touching any rig: the
    normal stroke paints the rim, and a wider, translucent stroke of the same path
    turns it into a halo.
    """
    engine._NOIR_RIM = "amber"

    def _stroke_if_ink(ctx, ink_outline, lw=3.5):
        if not ink_outline:
            ctx.new_path()
            return
        rim = CRIMSON if getattr(engine, "_NOIR_RIM", "amber") == "crimson" else AMBER
        sx, sy = ctx.get_matrix().transform_distance(1.0, 0.0)
        px_per_unit = max(1e-6, (sx * sx + sy * sy) ** 0.5)
        # Three passes: a wide atmospheric bloom, a mid falloff, then the lit edge.
        # Without the bloom the rim reads as a thin orange outline; noir needs the
        # light to sit *in the air* around the silhouette.
        for width_scale, alpha in ((lw * 5.0, 0.075), (lw * 2.4, 0.15)):
            ctx.set_source_rgba(rim[0], rim[1], rim[2], alpha)
            ctx.set_line_width(max(1.1, width_scale * px_per_unit * 0.50))
            ctx.stroke_preserve()
        # Lit edge: saturated amber, thin. The rim should model the light, not gild the
        # whole silhouette -- at full brightness on every contour it reads as tinsel.
        ctx.set_source_rgba(rim[0], rim[1] * 0.92, rim[2] * 0.82, 0.92)
        ctx.set_line_width(max(1.1, lw * 0.80 * px_per_unit * 0.50))
        ctx.stroke()
        ctx.new_path()

    engine._stroke_if_ink = _stroke_if_ink

    # A possessed/spectral beat switches the cast rim to crimson.
    original_puppet = engine.draw_full_body_puppet_34

    def draw_full_body_puppet_34(*args, **kwargs):
        red = bool(kwargs.get("red_eyes")) or kwargs.get("emotion") == "possessed"
        prev = getattr(engine, "_NOIR_RIM", "amber")
        engine._NOIR_RIM = "crimson" if red else "amber"
        try:
            return original_puppet(*args, **kwargs)
        finally:
            engine._NOIR_RIM = prev

    engine.draw_full_body_puppet_34 = draw_full_body_puppet_34


# ---------------------------------------------------------------------------
# Background grade
# ---------------------------------------------------------------------------
def grade_background(ctx, w, h, t):
    """Push the set toward midnight navy and crush the deepest values."""
    # Navy wash, multiplied in spirit: a low-alpha navy over everything already drawn.
    ctx.set_source_rgba(NAVY[0], NAVY[1], NAVY[2], 0.44)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    # Crush the floor and the corners into charcoal so silhouettes separate hard.
    floor = cairo.LinearGradient(0, h * 0.52, 0, h)
    floor.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
    floor.add_color_stop_rgba(0.55, CHARCOAL[0], CHARCOAL[1], CHARCOAL[2], 0.34)
    floor.add_color_stop_rgba(1.0, 0.004, 0.006, 0.014, 0.64)
    ctx.set_source(floor)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    # Telegraph the dark: a slight charcoal lift in the mid-darks so silhouettes read.
    pat = cairo.LinearGradient(0, 0, 0, h)
    pat.add_color_stop_rgba(0.0, CHARCOAL[0], CHARCOAL[1], CHARCOAL[2], 0.20)
    pat.add_color_stop_rgba(0.55, NAVY[0], NAVY[1], NAVY[2], 0.06)
    pat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.26)
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    # Warm lamp bloom low in frame, breathing with the diya flicker.
    flicker = 0.86 + 0.14 * math.sin(t * 7.3) * math.sin(t * 2.1 + 0.7)
    glow = cairo.RadialGradient(w * 0.5, h * 0.82, 40, w * 0.5, h * 0.82, w * 0.46 * flicker)
    glow.add_color_stop_rgba(0.0, AMBER[0], AMBER[1], AMBER[2], 0.16 * flicker)
    glow.add_color_stop_rgba(0.45, AMBER[0], AMBER[1], AMBER[2], 0.05)
    glow.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(glow)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


# ---------------------------------------------------------------------------
# Atmosphere: fog, dust, vignette, grain
# ---------------------------------------------------------------------------
def draw_fog(ctx, w, h, t, density=0.16):
    """Slow counter-drifting haze band across the lower third of frame.

    Kept as two wide horizontal gradients rather than per-pixel noise: it reads as
    atmosphere, stays cheap, and never flickers from frame to frame.
    """
    for y_frac, speed, alpha, height in ((0.58, 0.028, 1.0, 0.30), (0.76, -0.018, 0.8, 0.24)):
        phase = (t * speed) % 1.0
        cy = h * y_frac
        ctx.save()
        ctx.translate(((phase * 2.0) - 1.0) * w * 0.45, 0)
        pat = cairo.LinearGradient(-w * 0.25, 0, w * 1.25, 0)
        pat.add_color_stop_rgba(0.0, 0.10, 0.13, 0.20, 0.0)
        pat.add_color_stop_rgba(0.28, 0.20, 0.24, 0.33, density * alpha)
        pat.add_color_stop_rgba(0.52, 0.28, 0.32, 0.42, density * 1.5 * alpha)
        pat.add_color_stop_rgba(0.78, 0.20, 0.24, 0.33, density * alpha)
        pat.add_color_stop_rgba(1.0, 0.10, 0.13, 0.20, 0.0)
        ctx.set_source(pat)
        ctx.rectangle(-w * 0.25, cy - h * height / 2, w * 1.7, h * height)
        ctx.fill()
        ctx.restore()


def draw_grain(ctx, w, h, t, strength=0.016, seed=7):
    """Fine film grain, built as a buffer and blitted once.

    Grain is a full-frame random field. Drawing it shape-by-shape is the single
    slowest thing in this pipeline (tens of thousands of paths per frame), so the
    field is generated with numpy and handed to the surface in one write. It stays
    subtle: it should be felt, not seen.
    """
    import random

    try:
        import numpy as np
    except ImportError:                     # numpy-free fallback: skip grain, keep motion
        return

    gw, gh = max(1, w // 2), max(1, h // 2)
    rng = np.random.default_rng(int(t * 1000) * 2654435761 % (2 ** 31) + seed)
    noise = rng.random((gh, gw), dtype=np.float32)
    tone = np.where(rng.random((gh, gw), dtype=np.float32) > 0.5, 1.0, 0.0).astype(np.float32)
    alpha = (0.25 + 0.75 * noise) * strength

    rgba = np.empty((gh, gw, 4), dtype=np.float32)
    rgba[..., 0] = tone
    rgba[..., 1] = tone
    rgba[..., 2] = tone
    rgba[..., 3] = alpha

    grain = cairo.ImageSurface(cairo.FORMAT_ARGB32, gw, gh)
    if hasattr(grain, "set"):               # QA shim
        grain.set(rgba)
    else:                                   # real cairo: write straight into the pixel buffer
        buf = np.frombuffer(grain.get_data(), dtype=np.uint8)
        arr = np.frombuffer(_surface_bytes(grain), dtype=np.uint8).reshape(gh, gw, 4)
        arr[..., 0] = np.clip(rgba[..., 2] * 255, 0, 255)   # cairo is BGRA
        arr[..., 1] = np.clip(rgba[..., 1] * 255, 0, 255)
        arr[..., 2] = np.clip(rgba[..., 0] * 255, 0, 255)
        arr[..., 3] = np.clip(rgba[..., 3] * 255, 0, 255)
        grain.mark_dirty()

    ctx.save()
    ctx.scale(w / float(gw), h / float(gh))
    ctx.set_source_surface(grain, 0, 0)
    ctx.paint()
    ctx.restore()


def draw_noir_vignette(ctx, w, h, strength=0.86):
    """Harder vignette than the default, with a navy rather than black falloff."""
    pat = cairo.RadialGradient(w * 0.5, h * 0.46, h * 0.30, w * 0.5, h * 0.46, w * 0.76)
    pat.add_color_stop_rgba(0.0, NAVY[0], NAVY[1], NAVY[2], 0.0)
    pat.add_color_stop_rgba(0.55, NAVY[0], NAVY[1], NAVY[2], 0.30 * strength)
    pat.add_color_stop_rgba(0.82, 0.008, 0.012, 0.026, 0.66 * strength)
    pat.add_color_stop_rgba(1.0, 0.0, 0.004, 0.010, 0.90 * strength)
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


# ---------------------------------------------------------------------------
# Foreground frame (the 2.5D layer)
# ---------------------------------------------------------------------------
def _surface_size(surf):
    if hasattr(surf, "get_width"):
        return surf.get_width(), surf.get_height()
    return surf.width, surf.height


def _surface_bytes(surf):
    """Raw bytes for a cairo surface (pycairo, cairocffi and the QA shim)."""
    data = surf.get_data()
    if isinstance(data, tuple):          # some backends return (data, stride)
        data = data[0]
    return bytearray(data)


def _blur_surface(surf, radius):
    """Box-blur a surface a few times. Only used for the out-of-focus fg layer."""
    try:
        import numpy as np
    except ImportError:
        return surf
    sw, sh = _surface_size(surf)
    buf = np.frombuffer(_surface_bytes(surf), dtype=np.uint8).reshape(sh, sw, 4)
    out = buf.astype(np.float32)
    r = max(1, int(radius))
    for _ in range(3):
        # horizontal then vertical box pass
        pad = np.pad(out, ((0, 0), (r, r), (0, 0)), mode="edge")
        acc = np.zeros_like(out)
        for k in range(2 * r + 1):
            acc += pad[:, k:k + out.shape[1], :]
        out = acc / (2 * r + 1)
        pad = np.pad(out, ((r, r), (0, 0), (0, 0)), mode="edge")
        acc = np.zeros_like(out)
        for k in range(2 * r + 1):
            acc += pad[k:k + out.shape[0], :, :]
        out = acc / (2 * r + 1)
    # back to a drawable surface (real cairo has create_for_data; the QA shim wraps
    # numpy, so build through the common ImageSurface + set path when available)
    arr = np.clip(out, 0, 255).astype(np.uint8)
    if hasattr(cairo.ImageSurface, "create_for_data"):
        return cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32,
                                                  sw, sh, sw * 4)
    blurred = cairo.ImageSurface(cairo.FORMAT_ARGB32, sw, sh)
    rgba = np.empty((sh, sw, 4), dtype=np.float32)
    # cairo is BGRA premultiplied; with opaque silhouettes only B/R need swapping
    rgba[..., 0] = arr[..., 2] / 255.0
    rgba[..., 1] = arr[..., 1] / 255.0
    rgba[..., 2] = arr[..., 0] / 255.0
    rgba[..., 3] = arr[..., 3] / 255.0
    if hasattr(blurred, "set"):
        blurred.set(rgba)
        return blurred
    return blurred


def build_foreground(kind, w, h):
    """Near-black, out-of-focus foreground silhouettes.

    These have to be *big*: a thin rail reads as a scratch once blurred. Each element
    is a broad mass (window jamb, canopy, door frame) so the layer clearly occludes the
    midground, which is what sells the depth.
    """
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(0, 0, 0, 0)
    ctx.paint()
    ink = (0.008, 0.012, 0.024)

    def bar(x, y, bw, bh, alpha=1.0):
        ctx.set_source_rgba(ink[0], ink[1], ink[2], alpha)
        ctx.rectangle(x, y, bw, bh)
        ctx.fill()

    # A foreground layer may frame the shot but must never hide the subject, so every
    # element lives in the outer band of the frame: a heavy edge frame plus one
    # characterful accent (a mullion, a canopy limb, a door jamb) near a corner.
    edge = 0.13 if kind != "door_edge" else 0.10

    if kind == "window_bars":
        # Reveal at the left edge: jamb + one mullion, sitting outside the action.
        bar(-90, -70, 190, h + 140, 1.0)
        bar(30, -70, 54, h + 140, 1.0)
        bar(-90, h * 0.18, 260, 46, 1.0)
        bar(-90, h * 0.66, 260, 54, 1.0)
        bar(-90, h - 140, 300, 210, 1.0)
    elif kind == "branches":
        # Peepal canopy across the top, one heavy limb reaching in from the right.
        bar(-80, -80, w + 160, h * 0.11, 1.0)
        ctx.set_source_rgba(ink[0], ink[1], ink[2], 1.0)
        ctx.set_line_width(96)
        ctx.move_to(w * 1.06, -40)
        ctx.curve_to(w * 0.92, h * 0.20, w * 0.96, h * 0.10, w * 0.86, h * 0.26)
        ctx.stroke()
        for i in range(6):
            ctx.arc(w * (0.80 + 0.042 * i), h * (0.05 + 0.045 * (i % 3)), 96 - (i % 3) * 18, 0, 6.283185307179586)
            ctx.fill()
    elif kind == "door_edge":
        # Shot from inside a doorway: near-black jamb down the right edge, frame top/bottom.
        bar(w * 0.88, -80, w * 0.20, h + 160, 1.0)
        bar(w * 0.88 - 34, -80, 34, h + 160, 0.9)
        bar(-80, -80, w + 160, h * 0.09, 1.0)
        bar(-80, h * 0.93, w + 160, h * 0.12, 1.0)
    else:
        bar(0, 0, w, h * 0.09, 0.96)
        bar(0, h * 0.93, w, h * 0.12, 0.96)
        bar(0, 0, w * edge, h, 0.96)
        bar(w - w * edge, 0, w * edge, h, 0.96)

    return _blur_surface(surf, 22)


class ForegroundFrame:
    """Caches the parallax foreground per shot kind and drifts it slowly."""

    def __init__(self):
        self._cache = {}
        self._kind = None

    def kind_for(self, shot, t):
        """Pick a foreground accent that suits the set; never one that crosses the action."""
        name = ((getattr(shot, "set", None) or "") + " " + (getattr(shot, "name", "") or "")).lower()
        if any(k in name for k in ("street", "bahar", "gali", "peepal", "bike", "gate", "chhat", "roof")):
            return "branches"
        if any(k in name for k in ("door", "darwaza", "jamb", "knock", "kundi")):
            return "door_edge"
        if any(k in name for k in ("window", "khidki", "andhera", "room", "kamra", "kitchen", "rasoi")):
            return "window_bars"
        # Default: a light canopy, which reads as depth without blocking anything.
        return "branches" if (int(getattr(shot, "t0", 0)) // 45) % 2 else "window_bars"

    def draw(self, ctx, shot, t, w, h, strength=1.0):
        kind = self.kind_for(shot, t)
        if kind not in self._cache:
            self._cache[kind] = build_foreground(kind, w, h)
        surf = self._cache[kind]
        # Slower-than-world drift: the classic parallax tell.
        dx = math.sin(t * 0.07) * 26.0
        dy = math.cos(t * 0.05) * 10.0
        ctx.save()
        ctx.set_source_surface(surf, dx, dy)
        ctx.paint_with_alpha(strength)
        ctx.restore()


# ---------------------------------------------------------------------------
# Suspense: shake + crimson pulse
# ---------------------------------------------------------------------------
def shake_offset(t, shot):
    """Brief screen shake on suspense beats only (fx list is authored per shot)."""
    for fx in getattr(shot, "fx", []):
        if fx[0] == "shake" and fx[1] <= t < fx[1] + fx[2]:
            u = (t - fx[1]) / max(1e-6, fx[2])
            amp = fx[3] * (1.0 - u) ** 2
            return (math.sin(t * 61.0) * amp, math.cos(t * 47.0) * amp * 0.7)
    return (0.0, 0.0)


def crimson_pulse(ctx, w, h, amount):
    if amount <= 0.001:
        return
    pat = cairo.RadialGradient(w * 0.5, h * 0.5, h * 0.20, w * 0.5, h * 0.5, w * 0.66)
    pat.add_color_stop_rgba(0.0, CRIMSON[0], CRIMSON[1], CRIMSON[2], 0.0)
    pat.add_color_stop_rgba(1.0, CRIMSON[0], CRIMSON[1], CRIMSON[2], amount)
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


# ---------------------------------------------------------------------------
# Caption strip
# ---------------------------------------------------------------------------
def _word_colour(word):
    w = word.strip(".,!?\"'()—-").lower()
    if w in HORROR_WORDS:
        return CRIMSON
    if w in EMPHASIS_WORDS:
        return AMBER
    return (1.0, 1.0, 1.0)


def draw_caption_strip(ctx, w, h, text, size=54, emphasis_first=False):
    """Bold bottom-centre Hinglish caption on a translucent dark strip.

    Text is white; horror words are crimson; names and turns of the plot are amber.
    Width is measured per word so the strip hugs the line exactly.
    """
    if not text:
        return
    words = text.split()
    if not words:
        return

    # Auto-fit: long Hinglish lines are common, so shrink until the line fits the
    # safe width rather than letting it run off the frame.
    max_w = w * 0.84
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    for _ in range(12):
        ctx.set_font_size(size)
        space = size * 0.30
        widths = []
        for word in words:
            ext = ctx.text_extents(word)
            widths.append(ext[4] if len(ext) > 4 else ext[2])
        total = sum(widths) + space * (len(words) - 1)
        if total <= max_w or size <= 22:
            break
        size *= max_w / total * 0.995

    base_y = h - 96
    strip_h = size * 1.9
    strip_w = min(w * 0.92, total + size * 1.9)
    strip_x = (w - strip_w) / 2.0
    strip_y = base_y - size * 1.28

    # Dark translucent strip
    ctx.set_source_rgba(0.012, 0.016, 0.030, 0.62)
    ctx.rectangle(strip_x, strip_y, strip_w, strip_h)
    ctx.fill()
    # Thin amber rule on top of the strip, the only brightness in the lower frame
    ctx.set_source_rgba(AMBER[0], AMBER[1], AMBER[2], 0.55)
    ctx.set_line_width(2.0)
    ctx.move_to(strip_x + strip_w * 0.20, strip_y)
    ctx.line_to(strip_x + strip_w * 0.80, strip_y)
    ctx.stroke()

    x = (w - total) / 2.0
    for word, wd in zip(words, widths):
        col = _word_colour(word)
        # soft shadow keeps the line legible over a bright prop
        ctx.set_source_rgba(0, 0, 0, 0.55)
        ctx.move_to(x + 2, base_y + 2)
        ctx.show_text(word)
        ctx.set_source_rgba(col[0], col[1], col[2], 1.0)
        ctx.move_to(x, base_y)
        ctx.show_text(word)
        x += wd + space


class CaptionTrack:
    """Roman-Hinglish cues for the burnt-in subtitle strip, in script time."""

    def __init__(self, cues):
        self.cues = sorted(cues, key=lambda c: c["start"])

    @classmethod
    def from_timing(cls, timing_path):
        import json
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import captions as C
        with open(timing_path, encoding="utf-8") as fh:
            tl = json.load(fh)
        return cls(C.build_cues(tl["sentences"]))

    def at(self, t):
        lo, hi = 0, len(self.cues) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            c = self.cues[mid]
            if t < c["start"]:
                hi = mid - 1
            elif t >= c["end"]:
                lo = mid + 1
            else:
                return c
        return None

    def draw(self, ctx, t, w, h):
        cue = self.at(t)
        if not cue:
            return
        draw_caption_strip(ctx, w, h, cue["text"])


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------
def apply(engine, common):
    """Switch the film into Shadow-Noir. Returns the style tag."""
    if not IS_NOIR:
        return STYLE

    # Lineless sets/props like Style B, so the noir grade and rim-light own the image.
    engine.STYLE_LINELESS = True
    install_rim_ink(engine)

    # Register the overlay hooks the director/renderer look for.
    engine.NOIR = {
        "grade": grade_background,
        "fog": draw_fog,
        "grain": draw_grain,
        "vignette": draw_noir_vignette,
        "foreground": ForegroundFrame(),
        "shake": shake_offset,
        "pulse": crimson_pulse,
        "caption": draw_caption_strip,
    }
    return "NOIR"
