#!/usr/bin/env python3
"""
Manish The Tech 2D Horror Story Studio - Pure 2D Vector & Puppet Engine (v7.0, cairocffi/static-ffmpeg compatible)
Exact visual & animation parity with:
  - Style A (lineless_vector): Clean geometric lineless flat-vector dark horror
    motion graphics (e.g., Paanchvi Roti style)
  - Style B (cutout_ink): Thick ink-outlined hinged paper-doll cutout puppet
    animation (e.g., Terahvi Seedhi style)

Style B lineless flat-vector is the DEFAULT (no ink strokes on puppets, diyas or lanterns).
Set KHULA_STYLE=A to restore the original cutout-ink look.

Zero AI image generation. Zero static slideshows. Zero watermarks.
Streams 1920x1080 30fps BGRA frames directly to FFmpeg via pipe.
"""
import os

# Style B switch: lineless flat-vector art instead of cutout ink.
STYLE_LINELESS = (os.environ.get("KHULA_STYLE") or "B").strip().upper() != "A"  # default: Style B

import json
import math
import os
import shutil
import subprocess

try:  # Prefer cairocffi for consistent tuple text_extents across environments; fall back to PyCairo
    import cairocffi as cairo
except ImportError:  # pragma: no cover
    import cairo


def _text_size(ctx, text):
    """(width, height) of a text run; works with both PyCairo and cairocffi return types."""
    ext = ctx.text_extents(text)
    try:
        return ext.width, ext.height
    except AttributeError:
        return ext[2], ext[3]


def _resolve_ffmpeg():
    """System ffmpeg if present, else the static binary shipped by imageio-ffmpeg."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = _resolve_ffmpeg()


# ============================================================================
# 1. COLOR & EASING UTILITIES
# ============================================================================
def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (r, g, b, alpha)


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return 2 * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 2) / 2


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def load_lipsync(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("frames", [])


def get_mouth_state(lipsync_frames, frame_idx):
    if not lipsync_frames:
        return "closed"
    idx = max(0, min(frame_idx, len(lipsync_frames) - 1))
    return lipsync_frames[idx].get("mouth", "closed")


def is_blinking(t, offset=0.0, interval=3.4, blink_dur=0.14):
    phase = (t + offset) % interval
    return phase > (interval - blink_dur)


# ============================================================================
# 2. ATMOSPHERE, LIGHTING & VFX PRIMITIVES
# ============================================================================
def draw_radial_spotlight(ctx, w, h, cx, cy, inner_hex="#3A2212", outer_hex="#070709", radius=680, inner_alpha=0.85):
    ctx.set_source_rgba(*hex_rgba(outer_hex, 1.0))
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    pat = cairo.RadialGradient(cx, cy, 20, cx, cy, radius)
    pat.add_color_stop_rgba(0.0, *hex_rgba(inner_hex, inner_alpha))
    pat.add_color_stop_rgba(0.65, *hex_rgba(inner_hex, inner_alpha * 0.35))
    pat.add_color_stop_rgba(1.0, *hex_rgba(outer_hex, 0.0))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


_VIGNETTE_CACHE = {}


def draw_vignette(ctx, w, h, strength=0.72):
    iw, ih = int(round(w)), int(round(h))
    key = (iw, ih, round(float(strength), 4))
    surf = _VIGNETTE_CACHE.get(key)
    if surf is None:
        if len(_VIGNETTE_CACHE) >= 16:
            _VIGNETTE_CACHE.clear()
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, iw, ih)
        sctx = cairo.Context(surf)
        pat = cairo.RadialGradient(w / 2, h / 2, h * 0.28, w / 2, h / 2, w * 0.68)
        pat.add_color_stop_rgba(0, 0, 0, 0, 0.0)
        pat.add_color_stop_rgba(1, 0, 0, 0, strength)
        sctx.set_source(pat)
        sctx.rectangle(0, 0, w, h)
        sctx.fill()
        surf.flush()
        _VIGNETTE_CACHE[key] = surf
    ctx.set_source_surface(surf, 0, 0)
    ctx.paint()


def draw_flickering_diya(ctx, x, y, t, scale=1.0, ink_outline=None):
    ink_outline = (not STYLE_LINELESS) if ink_outline is None else ink_outline
    flicker = 1.0 + 0.06 * math.sin(t * 9.3) + 0.04 * math.cos(t * 15.7)
    # Warm glow halo
    pat = cairo.RadialGradient(x, y - 24 * scale, 5, x, y - 24 * scale, 180 * scale * flicker)
    pat.add_color_stop_rgba(0.0, 1.0, 0.78, 0.32, 0.55)
    pat.add_color_stop_rgba(0.5, 0.92, 0.52, 0.15, 0.22)
    pat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(pat)
    ctx.arc(x, y - 24 * scale, 180 * scale * flicker, 0, math.tau)
    ctx.fill()

    # Clay bowl
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.move_to(-36, 0)
    ctx.curve_to(-28, 22, 28, 22, 36, 0)
    ctx.line_to(28, -5)
    ctx.line_to(-28, -5)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#8C4A27"))
    ctx.fill_preserve()
    if ink_outline:
        ctx.set_source_rgba(0.06, 0.06, 0.06, 1.0)
        ctx.set_line_width(3.0)
        ctx.stroke()
    else:
        ctx.new_path()

    # Flame
    sway = math.sin(t * 11.2) * 3.5
    fh = 38 * flicker
    ctx.move_to(0, -4)
    ctx.curve_to(-14, -fh * 0.45, -8 + sway, -fh * 0.85, sway, -fh)
    ctx.curve_to(8 + sway, -fh * 0.85, 14, -fh * 0.45, 0, -4)
    ctx.set_source_rgba(*hex_rgba("#FFB703", 0.95))
    ctx.fill()

    ctx.move_to(0, -6)
    ctx.curve_to(-6, -fh * 0.35, -3 + sway * 0.5, -fh * 0.65, sway * 0.5, -fh * 0.72)
    ctx.curve_to(3 + sway * 0.5, -fh * 0.65, 6, -fh * 0.35, 0, -6)
    ctx.set_source_rgba(1.0, 0.98, 0.82, 0.95)
    ctx.fill()
    ctx.restore()


def draw_swinging_lantern(ctx, x, y, t, scale=1.0, ink_outline=None):
    ink_outline = (not STYLE_LINELESS) if ink_outline is None else ink_outline
    swing = math.sin(t * 2.8) * 0.08
    flicker = 1.0 + 0.05 * math.sin(t * 10.5)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(swing)
    ctx.scale(scale, scale)

    # Light cone/halo
    pat = cairo.RadialGradient(0, 52, 8, 0, 52, 260 * flicker)
    pat.add_color_stop_rgba(0.0, 1.0, 0.82, 0.35, 0.50)
    pat.add_color_stop_rgba(0.45, 0.95, 0.62, 0.18, 0.20)
    pat.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
    ctx.set_source(pat)
    ctx.arc(0, 52, 260 * flicker, 0, math.tau)
    ctx.fill()

    # Handle ring
    ctx.set_line_width(4.0)
    ctx.set_source_rgba(*hex_rgba("#2B2B2B"))
    ctx.arc(0, 8, 12, math.pi, 0)
    ctx.stroke()

    # Glass body
    ctx.move_to(-22, 24)
    ctx.line_to(22, 24)
    ctx.line_to(26, 78)
    ctx.line_to(-26, 78)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#FFD166", 0.85))
    ctx.fill_preserve()
    if ink_outline:
        ctx.set_source_rgba(0.07, 0.07, 0.07, 1.0)
        ctx.set_line_width(3.5)
        ctx.stroke()
    else:
        ctx.new_path()

    # Cap & Base
    for rx, ry, rw, rh in [(-28, 16, 56, 10), (-30, 76, 60, 14)]:
        ctx.rectangle(rx, ry, rw, rh)
        ctx.set_source_rgba(*hex_rgba("#3D342E"))
        ctx.fill_preserve()
        if ink_outline:
            ctx.set_source_rgba(0.07, 0.07, 0.07, 1.0)
            ctx.set_line_width(3.5)
            ctx.stroke()
        else:
            ctx.new_path()

    # Inner flame
    ctx.move_to(0, 68)
    ctx.curve_to(-9, 54, -5, 42, 0, 36 * flicker)
    ctx.curve_to(5, 42, 9, 54, 0, 68)
    ctx.set_source_rgba(1.0, 0.96, 0.72, 0.95)
    ctx.fill()
    ctx.restore()


def draw_floating_particles(ctx, w, h, t, count=36, color_hex="#FFFFFF", mode="dust", alpha_scale=0.55):
    for i in range(count):
        seed = (i * 9301 + 49297) % 233280
        rx = (seed % 1000) / 1000.0
        ry = ((seed * 7) % 1000) / 1000.0
        sz = 2.0 + (i % 4) * 1.4
        if mode == "snow":
            px = (rx * w + math.sin(t * 1.3 + i) * 35 + t * 28) % w
            py = (ry * h + t * (45 + (i % 5) * 14)) % h
        elif mode == "ash":
            px = (rx * w + math.sin(t * 2.1 + i) * 28) % w
            py = (ry * h - t * (38 + (i % 4) * 12)) % h
        elif mode == "embers":
            px = (rx * w + math.sin(t * 3.0 + i) * 42) % w
            py = (ry * h - t * (70 + (i % 5) * 18)) % h
        else:  # dust
            px = (rx * w + math.sin(t * 0.7 + i) * 22) % w
            py = (ry * h + math.cos(t * 0.6 + i * 1.3) * 18) % h
        a = alpha_scale * (0.45 + 0.55 * abs(math.sin(t * 1.8 + i)))
        ctx.set_source_rgba(*hex_rgba(color_hex, a))
        ctx.arc(px, py, sz, 0, math.tau)
        ctx.fill()


def draw_sepia_flashback(ctx, w, h, t):
    # Warm sepia wash
    ctx.set_source_rgba(*hex_rgba("#B5894C", 0.24))
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    # Vertical film scratches
    ctx.set_line_width(1.6)
    for i in range(4):
        sx = ((i * 437 + int(t * 14) * (17 + i * 9)) % w)
        ctx.set_source_rgba(0.95, 0.88, 0.72, 0.22)
        ctx.move_to(sx, 0)
        ctx.line_to(sx + math.sin(t + i) * 2, h)
        ctx.stroke()
    draw_vignette(ctx, w, h, strength=0.68)


def draw_shockwave_rings(ctx, cx, cy, progress, color_hex="#FFFFFF", ring_count=3):
    for r_idx in range(ring_count):
        p = progress - r_idx * 0.16
        if 0.0 < p < 1.0:
            rad = 35 + 480 * ease_out(p)
            alpha = 0.75 * (1.0 - p)
            ctx.set_source_rgba(*hex_rgba(color_hex, alpha))
            ctx.set_line_width(max(1.2, 4.5 * (1.0 - p)))
            ctx.new_sub_path()
            ctx.arc(cx, cy, rad, 0, math.tau)
            ctx.stroke()


def jumpscare_shake(local_t, dur=0.35, amp=26.0):
    if local_t < 0 or local_t > dur:
        return (0.0, 0.0, 1.0)
    decay = 1.0 - (local_t / dur)
    dx = math.sin(local_t * 82.0) * amp * decay
    dy = math.cos(local_t * 97.0) * amp * 0.7 * decay
    sc = 1.0 + 0.05 * decay
    return (dx, dy, sc)


# ============================================================================
# 3. MODULAR INDIAN 2D CHARACTER RIGS (STYLE A LINELESS & STYLE B CUTOUT INK)
# ============================================================================
def _stroke_if_ink(ctx, ink_outline, lw=3.5):
    if ink_outline:
        ctx.set_source_rgba(0.06, 0.06, 0.06, 1.0)
        ctx.set_line_width(lw)
        ctx.stroke()
    else:
        ctx.new_path()


def draw_character_bust(
    ctx, cx, cy, scale=1.0, t=0.0,
    style="lineless_vector",
    skin="#8D5A3B",
    hair="#181515",
    shirt="#2A3E68",
    hood_color=None,       # e.g. "#E8E2D8" for Dadi saree hood, "#1E4D3B" for Maa dupatta
    hood_border="#8B1E24", # saree/dupatta border trim
    bindi_color=None,      # e.g. "#C1121F"
    tilak=False,           # 3 horizontal vibhuti lines + red dot for Tantrik/Pandit
    mustache=False,
    beard_color=None,
    glasses=False,
    nose_pin=False,
    earrings=False,
    mouth_state="closed",  # "closed" | "half" | "open"
    emotion="neutral",     # "neutral" | "scared" | "angry" | "sad" | "human_villain" | "possessed" | "sinister"
    look_x=0.0,            # -1.0 (left) to +1.0 (right)
    look_y=0.0,
    red_eyes=False,
    sweat=False,
    tears=False,
    blink_offset=0.0
):
    ink = (style == "cutout_ink")
    breath_y = math.sin(t * 2.1) * 3.5 * scale
    blinking = is_blinking(t, offset=blink_offset)

    ctx.save()
    ctx.translate(cx, cy + breath_y)
    ctx.scale(scale, scale)

    # 1. Back hood / saree pallu drape (anchored deep down to y=480 to prevent floating cutout edge)
    if hood_color:
        ctx.move_to(-195, 480)
        ctx.curve_to(-178, 140, -142, -185, 0, -195)
        ctx.curve_to(142, -185, 178, 140, 195, 480)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(hood_color))
        ctx.fill_preserve()
        if hood_border:
            ctx.set_source_rgba(*hex_rgba(hood_border))
            ctx.set_line_width(10.0)
            ctx.stroke_preserve()
        _stroke_if_ink(ctx, ink, 4.0)

    # 2. Shoulders / Torso (anchored deep down to y=480 with soft curved shoulders)
    ctx.move_to(-185, 480)
    ctx.curve_to(-165, 210, -118, 122, 0, 118)
    ctx.curve_to(118, 122, 165, 210, 185, 480)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(shirt))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink, 4.0)
    # Subtle neckline V-seam
    ctx.set_source_rgba(0, 0, 0, 0.18)
    ctx.set_line_width(3.2)
    ctx.move_to(-32, 124)
    ctx.curve_to(-10, 154, 10, 154, 32, 124)
    ctx.stroke()

    # Neck
    ctx.rectangle(-28, 72, 56, 62)
    ctx.set_source_rgba(*hex_rgba(skin))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink, 3.0)
    # Neck shadow under chin
    ctx.set_source_rgba(0, 0, 0, 0.22)
    ctx.arc(0, 74, 34, 0, math.pi)
    ctx.fill()

    # 3. Ears
    for side in (-1, 1):
        ctx.save()
        ctx.translate(side * 98, -10)
        ctx.scale(0.65, 1.0)
        ctx.arc(0, 0, 24, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(skin))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink, 3.5)
        ctx.restore()
        if earrings:
            ctx.set_source_rgba(*hex_rgba("#F5B700"))
            ctx.set_line_width(4.5)
            ctx.arc(side * 102, 16, 10, 0, math.tau)
            ctx.stroke()

    # 4. Head shape (tapered organic oval)
    ctx.move_to(0, -142)
    ctx.curve_to(96, -142, 106, -45, 92, 32)
    ctx.curve_to(78, 92, 34, 118, 0, 120)
    ctx.curve_to(-34, 118, -78, 92, -92, 32)
    ctx.curve_to(-106, -45, -96, -142, 0, -142)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(skin))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink, 4.0)

    # Subtle cheek/jaw side shading (lineless depth)
    if not ink:
        pat = cairo.LinearGradient(-100, 0, 100, 0)
        pat.add_color_stop_rgba(0.0, 0, 0, 0, 0.16)
        pat.add_color_stop_rgba(0.25, 0, 0, 0, 0.0)
        pat.add_color_stop_rgba(0.75, 0, 0, 0, 0.0)
        pat.add_color_stop_rgba(1.0, 0, 0, 0, 0.16)
        ctx.set_source(pat)
        ctx.move_to(0, -142)
        ctx.curve_to(96, -142, 106, -45, 92, 32)
        ctx.curve_to(78, 92, 34, 118, 0, 120)
        ctx.curve_to(-34, 118, -78, 92, -92, 32)
        ctx.curve_to(-106, -45, -96, -142, 0, -142)
        ctx.fill()

    # 5. Hair (spiky/parted top if no hood, or gray parted hairline under hood)
    if hood_color:
        ctx.move_to(-88, -68)
        ctx.curve_to(-68, -134, 68, -134, 88, -68)
        ctx.curve_to(50, -98, 12, -104, 0, -112)
        ctx.curve_to(-12, -104, -50, -98, -88, -68)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.fill()
    else:
        ctx.move_to(-98, -32)
        ctx.curve_to(-110, -135, -55, -162, 0, -158)
        ctx.curve_to(55, -162, 110, -135, 98, -32)
        ctx.line_to(84, -76)
        ctx.line_to(52, -92)
        ctx.line_to(26, -68)
        ctx.line_to(0, -98)
        ctx.line_to(-28, -66)
        ctx.line_to(-58, -90)
        ctx.line_to(-84, -74)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink, 3.5)

    # 6. Forehead marks (Bindi / Tilak)
    if bindi_color:
        ctx.set_source_rgba(*hex_rgba(bindi_color))
        ctx.arc(0, -64, 7.5, 0, math.tau)
        ctx.fill()
    if tilak:
        ctx.set_source_rgba(0.92, 0.92, 0.92, 0.92)
        ctx.set_line_width(4.5)
        for ty in (-78, -68, -58):
            ctx.move_to(-32, ty)
            ctx.line_to(32, ty)
            ctx.stroke()
        ctx.set_source_rgba(*hex_rgba("#D62828"))
        ctx.arc(0, -68, 6.5, 0, math.tau)
        ctx.fill()

    # 7. Eyes (multi-layer + blink + pupil dart + red horror glow)
    for side in (-1, 1):
        ex, ey = side * 40, -24
        if blinking and not red_eyes:
            ctx.set_source_rgba(0.10, 0.07, 0.06, 0.9)
            ctx.set_line_width(4.0)
            ctx.move_to(ex - 20, ey)
            ctx.curve_to(ex - 8, ey + 7, ex + 8, ey + 7, ex + 20, ey)
            ctx.stroke()
        else:
            # Sclera
            ctx.save()
            ctx.translate(ex, ey)
            ctx.scale(1.0, 0.78 if emotion != "scared" else 0.95)
            ctx.arc(0, 0, 21, 0, math.tau)
            if red_eyes or emotion == "possessed":
                ctx.set_source_rgba(0.08, 0.04, 0.05, 1.0)
            else:
                ctx.set_source_rgba(0.96, 0.95, 0.92, 1.0)
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink, 3.0)
            ctx.restore()

            # Pupil / Iris
            px = ex + look_x * 6.5
            py = ey + look_y * 4.5
            if red_eyes or emotion == "possessed":
                pat = cairo.RadialGradient(px, py, 1, px, py, 18)
                pat.add_color_stop_rgba(0.0, 1.0, 0.15, 0.15, 1.0)
                pat.add_color_stop_rgba(0.5, 0.9, 0.05, 0.05, 0.7)
                pat.add_color_stop_rgba(1.0, 0.9, 0.0, 0.0, 0.0)
                ctx.set_source(pat)
                ctx.arc(px, py, 18, 0, math.tau)
                ctx.fill()
                ctx.set_source_rgba(1.0, 0.85, 0.85, 0.95)
                ctx.arc(px, py, 3.5, 0, math.tau)
                ctx.fill()
            else:
                ctx.set_source_rgba(0.12, 0.08, 0.06, 1.0)
                ctx.arc(px, py, 9.5 if emotion != "scared" else 7.0, 0, math.tau)
                ctx.fill()
                # Specular catchlight
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.9)
                ctx.arc(px - 3, py - 3, 2.8, 0, math.tau)
                ctx.fill()

        # Eyebrows
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.set_line_width(5.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if emotion in ("angry", "sinister", "human_villain"):
            ctx.move_to(ex - side * 20, ey - 22)
            ctx.line_to(ex + side * 20, ey - 32)
        elif emotion == "scared" or emotion == "sad":
            ctx.move_to(ex - side * 20, ey - 32)
            ctx.line_to(ex + side * 20, ey - 22)
        else:
            ctx.move_to(ex - 20, ey - 26)
            ctx.curve_to(ex, ey - 32, ex, ey - 32, ex + 20, ey - 26)
        ctx.stroke()

    # Glasses (optional, like Nani / Dadaji)
    if glasses:
        ctx.set_source_rgba(0.12, 0.12, 0.12, 0.95)
        ctx.set_line_width(3.8)
        for side in (-1, 1):
            ctx.arc(side * 40, -24, 26, 0, math.tau)
            ctx.stroke()
        ctx.move_to(-14, -24)
        ctx.line_to(14, -24)
        ctx.stroke()

    # Cold half-lidded upper-eyelid shadow for human_villain (calculating, grounded dread)
    if emotion == "human_villain" and not blinking:
        for side in (-1, 1):
            ex, ey = side * 40, -24
            ctx.set_source_rgba(*hex_rgba(skin, 0.92))
            ctx.rectangle(ex - 23, ey - 22, 46, 11)
            ctx.fill()
            ctx.set_source_rgba(0.10, 0.06, 0.05, 0.85)
            ctx.set_line_width(3.2)
            ctx.move_to(ex - 21, ey - 11)
            ctx.line_to(ex + 21, ey - 11)
            ctx.stroke()

    # 8. Nose & Nose pin
    ctx.set_source_rgba(0, 0, 0, 0.26)
    ctx.set_line_width(3.2)
    ctx.move_to(0, -12)
    ctx.line_to(-4, 22)
    ctx.line_to(8, 25)
    ctx.stroke()
    if nose_pin:
        ctx.set_source_rgba(*hex_rgba("#F5B700"))
        ctx.arc(12, 22, 4.0, 0, math.tau)
        ctx.fill()

    # 9. Beard / Mustache (optional)
    if beard_color:
        ctx.set_source_rgba(*hex_rgba(beard_color))
        ctx.set_line_width(4.0)
        for bx in range(-62, 65, 12):
            ctx.move_to(bx, 68)
            ctx.line_to(bx * 0.92, 136 + (abs(bx) % 10))
            ctx.stroke()
    if mustache:
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.move_to(0, 40)
        ctx.curve_to(-18, 34, -36, 44, -46, 52)
        ctx.curve_to(-26, 52, -12, 48, 0, 45)
        ctx.curve_to(12, 48, 26, 52, 46, 52)
        ctx.curve_to(36, 44, 18, 34, 0, 40)
        ctx.fill()

    # 10. Audio-Driven Lip-Sync Mouth (closed / half / open)
    my = 62
    if emotion == "human_villain" and mouth_state == "closed":
        # Cold, calculating asymmetric human smirk (strictly NO monster fangs)
        ctx.set_source_rgba(0.16, 0.06, 0.06, 0.95)
        ctx.set_line_width(4.2)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-24, my + 4)
        ctx.curve_to(-4, my + 6, 12, my + 2, 28, my - 7)
        ctx.stroke()
    elif emotion == "sinister":
        # Wide creepy smile with jagged teeth
        ctx.move_to(-48, my - 4)
        ctx.curve_to(-20, my + 34, 20, my + 34, 48, my - 4)
        ctx.curve_to(20, my + 8, -20, my + 8, -48, my - 4)
        ctx.set_source_rgba(0.08, 0.02, 0.03, 1.0)
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.95, 0.95, 0.95)
        for tx in range(-36, 37, 12):
            ctx.move_to(tx - 4, my + 3)
            ctx.line_to(tx, my + 16)
            ctx.line_to(tx + 4, my + 3)
            ctx.fill()
    elif mouth_state == "open":
        ctx.save()
        ctx.translate(0, my + 4)
        ctx.scale(1.0, 0.72)
        ctx.arc(0, 0, 22, 0, math.tau)
        ctx.set_source_rgba(0.14, 0.04, 0.05, 1.0)
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink, 2.8)
        # Subtle upper teeth
        ctx.set_source_rgba(0.94, 0.92, 0.88, 0.92)
        ctx.rectangle(-12, -17, 24, 6)
        ctx.fill()
        ctx.restore()
    elif mouth_state == "half":
        ctx.save()
        ctx.translate(0, my + 2)
        ctx.scale(1.0, 0.42)
        ctx.arc(0, 0, 17, 0, math.tau)
        ctx.set_source_rgba(0.18, 0.06, 0.07, 1.0)
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink, 2.5)
        ctx.restore()
    else:
        ctx.set_source_rgba(0.16, 0.07, 0.07, 0.92)
        ctx.set_line_width(4.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if emotion in ("scared", "sad"):
            ctx.move_to(-20, my + 6)
            ctx.curve_to(-8, my - 4, 8, my - 4, 20, my + 6)
        elif emotion == "smile":
            ctx.move_to(-24, my - 4)
            ctx.curve_to(-10, my + 10, 10, my + 10, 24, my - 4)
        else:
            ctx.move_to(-22, my)
            ctx.curve_to(-6, my + 4, 6, my + 4, 22, my)
        ctx.stroke()

    # 11. Sweat drops / Tears
    if sweat:
        drop_y = -68 + ((t * 24) % 34)
        ctx.set_source_rgba(0.78, 0.92, 1.0, 0.85)
        ctx.move_to(68, drop_y - 12)
        ctx.curve_to(61, drop_y, 61, drop_y + 8, 68, drop_y + 8)
        ctx.curve_to(75, drop_y + 8, 75, drop_y, 68, drop_y - 12)
        ctx.fill()
    if tears:
        for side in (-1, 1):
            ty = -4 + ((t * 32 + (side * 12)) % 56)
            ctx.set_source_rgba(0.75, 0.90, 1.0, 0.82)
            ctx.arc(side * 38, ty, 4.5, 0, math.tau)
            ctx.fill()

    ctx.restore()


# ============================================================================
# 4. ARTICULATED 5-FINGER HAND & FOREARM (FOR CLOSE-UP ACTION SHOTS)
# ============================================================================
def draw_articulated_hand(
    ctx,
    x,
    y,
    angle=0.0,
    scale=1.0,
    skin="#8D5A3B",
    sleeve="#E8E2D8",
    bangles=None,
    ink_outline=False,
    flip_x=False,
    grip=0.0,
    spread=0.22,
):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    ctx.scale(-scale if flip_x else scale, scale)

    sr, sg, sb, _ = hex_rgba(skin)
    slr, slg, slb, _ = hex_rgba(sleeve)

    # Wrist bridge (continuous forearm entering sleeve cuff seamlessly)
    ctx.move_to(-106, -22)
    ctx.line_to(-38, -21)
    ctx.line_to(-38, 22)
    ctx.line_to(-106, 24)
    ctx.close_path()
    ctx.set_source_rgba(sr * 0.94, sg * 0.94, sb * 0.94, 1.0)
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 2.8)

    def _continuous_finger(bx, by, l1, l2, l3, w0, base_sp, grip_mul, sh):
        """Single continuous organic 3-phalanx finger contour (no robotic joint rings)."""
        a1 = base_sp * (0.4 + spread * 0.85) + grip * 0.68 * grip_mul
        a2 = a1 + grip * 0.85 * grip_mul + 0.05
        a3 = a2 + grip * 0.72 * grip_mul + 0.04
        j1x, j1y = bx + math.cos(a1) * l1, by + math.sin(a1) * l1
        j2x, j2y = j1x + math.cos(a2) * l2, j1y + math.sin(a2) * l2
        tx, ty = j2x + math.cos(a3) * l3, j2y + math.sin(a3) * l3

        n1x, n1y = -math.sin(a1), math.cos(a1)
        n2x, n2y = -math.sin(a2), math.cos(a2)
        n3x, n3y = -math.sin(a3), math.cos(a3)
        w1, w2, w3 = w0 * 0.90, w0 * 0.78, w0 * 0.65

        ctx.move_to(bx + n1x * w0, by + n1y * w0)
        ctx.line_to(j1x + n1x * w1, j1y + n1y * w1)
        ctx.line_to(j2x + n2x * w2, j2y + n2y * w2)
        ctx.line_to(tx + n3x * w3, ty + n3y * w3)
        ctx.arc(tx, ty, w3, a3 + math.pi * 0.5, a3 - math.pi * 0.5)
        ctx.line_to(j2x - n2x * w2, j2y - n2y * w2)
        ctx.line_to(j1x - n1x * w1, j1y - n1y * w1)
        ctx.line_to(bx - n1x * w0, by - n1y * w0)
        ctx.close_path()
        ctx.set_source_rgba(min(1.0, sr * sh), min(1.0, sg * sh), min(1.0, sb * sh), 1.0)
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, 2.3)

        # Subtle skin knuckle creases (soft lines, not black circles)
        ctx.set_source_rgba(sr * 0.52, sg * 0.44, sb * 0.40, 0.45)
        ctx.set_line_width(1.3)
        for jx_k, jy_k, nx_k, ny_k, wk in ((j1x, j1y, n1x, n1y, w1 * 0.55), (j2x, j2y, n2x, n2y, w2 * 0.50)):
            ctx.move_to(jx_k - nx_k * wk, jy_k - ny_k * wk)
            ctx.line_to(jx_k + nx_k * wk, jy_k + ny_k * wk)
            ctx.stroke()

        # Subtle fingernail
        if grip < 0.55:
            cx_n = tx - math.cos(a3) * (w3 * 0.85)
            cy_n = ty - math.sin(a3) * (w3 * 0.85)
            ctx.save()
            ctx.translate(cx_n, cy_n)
            ctx.rotate(a3)
            ctx.scale(w3 * 0.85, w3 * 0.60)
            ctx.arc(0, 0, 1.0, 0, math.tau)
            ctx.restore()
            ctx.set_source_rgba(min(1.0, sr * 1.15 + 0.08), min(1.0, sg * 1.11 + 0.06), min(1.0, sb * 1.09 + 0.06), 0.70)
            ctx.fill()

    # 4 Fingers back-to-front (little -> ring -> middle -> index)
    finger_specs = [
        (24, 21, 22, 16, 12, 5.5, 0.22, 1.08, 0.88),
        (30, 7,  26, 19, 14, 6.2, 0.07, 1.03, 0.93),
        (33, -7, 29, 21, 15, 6.6, -0.04, 1.00, 0.97),
        (30, -21, 26, 19, 14, 6.2, -0.16, 0.96, 1.00),
    ]
    for spec in finger_specs:
        _continuous_finger(*spec)

    # Sculpted metacarpal palm merging cleanly over finger bases & wrist
    ctx.move_to(-52, -21)
    ctx.curve_to(-20, -30, 16, -32, 33, -25)
    ctx.curve_to(41, -13, 41, 14, 28, 27)
    ctx.curve_to(8, 32, -22, 28, -52, 22)
    ctx.close_path()
    ctx.set_source_rgba(sr, sg, sb, 1.0)
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 2.7)
    # Cover wrist seam inside palm
    ctx.rectangle(-56, -19, 10, 38)
    ctx.set_source_rgba(sr, sg, sb, 1.0)
    ctx.fill()

    # Subtle palmar crease
    ctx.set_source_rgba(sr * 0.52, sg * 0.45, sb * 0.42, 0.40)
    ctx.set_line_width(1.5)
    ctx.move_to(-14, -15)
    ctx.curve_to(4, -4, 10, 9, 0, 20)
    ctx.stroke()

    # Opposable continuous thumb
    ta1 = -0.64 - spread * 0.26 + grip * 0.58
    ta2 = ta1 + 0.18 + grip * 0.62
    tbx, tby = -8, -19
    tjx, tjy = tbx + math.cos(ta1) * 24, tby + math.sin(ta1) * 24
    ttx, tty = tjx + math.cos(ta2) * 19, tjy + math.sin(ta2) * 19
    tn1x, tn1y = -math.sin(ta1), math.cos(ta1)
    tn2x, tn2y = -math.sin(ta2), math.cos(ta2)
    ctx.move_to(tbx + tn1x * 7.8, tby + tn1y * 7.8)
    ctx.line_to(tjx + tn1x * 6.6, tjy + tn1y * 6.6)
    ctx.line_to(ttx + tn2x * 5.3, tty + tn2y * 5.3)
    ctx.arc(ttx, tty, 5.3, ta2 + math.pi * 0.5, ta2 - math.pi * 0.5)
    ctx.line_to(tjx - tn2x * 6.6, tjy - tn2y * 6.6)
    ctx.line_to(tbx - tn1x * 7.2, tby - tn1y * 7.2)
    ctx.close_path()
    ctx.set_source_rgba(min(1.0, sr * 1.02), min(1.0, sg * 1.02), min(1.0, sb * 1.02), 1.0)
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 2.4)
    # Blend thumb base seamlessly into palm
    ctx.arc(tbx + 2, tby + 3, 6.2, 0, math.tau)
    ctx.set_source_rgba(sr, sg, sb, 1.0)
    ctx.fill()

    # Tapered sleeve drawn LAST over wrist entry so cuff overlaps forearm naturally
    ctx.move_to(-330, -44)
    ctx.curve_to(-230, -40, -148, -34, -80, -28)
    ctx.curve_to(-74, -10, -74, 10, -80, 30)
    ctx.curve_to(-148, 36, -230, 42, -330, 46)
    ctx.close_path()
    lg_sl = cairo.LinearGradient(-200, -44, -200, 46)
    lg_sl.add_color_stop_rgba(0.0, min(1.0, slr * 1.12), min(1.0, slg * 1.12), min(1.0, slb * 1.12), 1.0)
    lg_sl.add_color_stop_rgba(1.0, slr * 0.74, slg * 0.74, slb * 0.74, 1.0)
    ctx.set_source(lg_sl)
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 3.4)

    if bangles:
        for idx, bcol in enumerate(bangles):
            ctx.save()
            ctx.translate(-68 + idx * 9, 0)
            ctx.rectangle(-3, -25, 6, 50)
            ctx.set_source_rgba(*hex_rgba(bcol))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, 1.8)
            ctx.restore()

    ctx.restore()


# ============================================================================
# 5. STYLE B: FULL-BODY HINGED PAPER-DOLL PUPPET (WALKING / CLIMBING / LANTERN)
# ============================================================================
def draw_puppet_character(
    ctx, x, y, scale=1.0, t=0.0,
    skin="#8D5A3B", outfit="#EAE4D8", trim="#2A4D69", hair="#E5E5E5",
    walk_phase=0.0, left_arm_deg=18.0, right_arm_deg=-18.0,
    hold_lantern_right=False, glasses=False, facing="front", mouth_state="closed"
):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    lw = 4.0

    # Legs with walk cycle
    leg_swing = math.sin(walk_phase) * 18.0
    for side, ang in [(-1, leg_swing), (1, -leg_swing)]:
        ctx.save()
        ctx.translate(side * 18, 90)
        ctx.rotate(math.radians(ang))
        ctx.rectangle(-10, 0, 20, 74)
        ctx.set_source_rgba(*hex_rgba(skin))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
        # Foot
        ctx.arc(0, 76, 12, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba("#4A3525"))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
        ctx.restore()

    # Arms (hinged joints)
    for side, deg in [(-1, left_arm_deg), (1, right_arm_deg)]:
        ctx.save()
        ctx.translate(side * 42, -22)
        ctx.rotate(math.radians(deg))
        ctx.rectangle(-11, 0, 22, 78)
        ctx.set_source_rgba(*hex_rgba(outfit))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
        # Joint hinge dot
        ctx.arc(0, 4, 8, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(outfit))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 3.0)
        # Hand
        ctx.arc(0, 84, 13, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(skin))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
        if side == 1 and hold_lantern_right:
            draw_swinging_lantern(ctx, 0, 84, t, scale=0.75, ink_outline=True)
        ctx.restore()

    # Torso / Dress
    ctx.move_to(-38, -32)
    ctx.line_to(38, -32)
    ctx.line_to(52, 108)
    ctx.line_to(-52, 108)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(outfit))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, True, lw)

    # Diagonal saree/strap trim
    if trim:
        ctx.set_source_rgba(*hex_rgba(trim))
        ctx.set_line_width(7.0)
        ctx.move_to(-34, -28)
        ctx.line_to(44, 96)
        ctx.stroke()

    # Head
    if facing == "back":
        ctx.arc(0, -76, 44, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
        # Hair bun
        ctx.arc(0, -120, 22, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, lw)
    else:
        draw_character_bust(
            ctx, 0, -76, scale=0.42, t=t, style="cutout_ink",
            skin=skin, hair=hair, shirt=outfit, glasses=glasses,
            mouth_state=mouth_state
        )

    ctx.restore()


# ============================================================================
# 6. HORROR PROPS: NIGHT WINDOW, PENDULUM CLOCK, CHAPTER CARD, POP-UP TEXT
# ============================================================================
def draw_night_window(ctx, cx, cy, w, h, t, red_eyes_alpha=0.0, snow=False):
    x0, y0 = cx - w / 2, cy - h / 2
    # Night sky inside window
    ctx.rectangle(x0, y0, w, h)
    ctx.set_source_rgba(*hex_rgba("#121A33"))
    ctx.fill()

    # Full moon
    ctx.set_source_rgba(*hex_rgba("#D8E2F2", 0.92))
    ctx.arc(x0 + w * 0.24, y0 + h * 0.24, min(w, h) * 0.13, 0, math.tau)
    ctx.fill()

    # Swaying tree silhouette outside
    sway = math.sin(t * 1.4) * 8.0
    ctx.set_source_rgba(*hex_rgba("#080B14", 0.95))
    ctx.rectangle(x0 + w * 0.68, y0 + h * 0.45, 28, h * 0.55)
    ctx.fill()
    for ox, oy, rad in [(0.62, 0.36, 78), (0.76, 0.32, 86), (0.68, 0.22, 72), (0.82, 0.48, 65)]:
        ctx.arc(x0 + w * ox + sway, y0 + h * oy, rad, 0, math.tau)
        ctx.fill()

    # Glowing crimson eyes in the tree/darkness
    if red_eyes_alpha > 0.01:
        ex, ey = x0 + w * 0.70 + sway * 0.5, y0 + h * 0.38
        for side in (-16, 16):
            pat = cairo.RadialGradient(ex + side, ey, 2, ex + side, ey, 24)
            pat.add_color_stop_rgba(0, 1.0, 0.12, 0.12, red_eyes_alpha)
            pat.add_color_stop_rgba(1, 1.0, 0.0, 0.0, 0.0)
            ctx.set_source(pat)
            ctx.arc(ex + side, ey, 24, 0, math.tau)
            ctx.fill()

    if snow:
        ctx.save()
        ctx.rectangle(x0, y0, w, h)
        ctx.clip()
        draw_floating_particles(ctx, int(w + x0), int(h + y0), t, count=28, color_hex="#E2EEFF", mode="snow", alpha_scale=0.65)
        ctx.restore()

    # Window iron bars & wooden sill
    ctx.set_source_rgba(*hex_rgba("#4A301D"))
    ctx.set_line_width(14.0)
    ctx.rectangle(x0, y0, w, h)
    ctx.stroke()
    ctx.set_line_width(8.0)
    for i in range(1, 6):
        bx = x0 + (w / 6.0) * i
        ctx.move_to(bx, y0)
        ctx.line_to(bx, y0 + h)
        ctx.stroke()
    ctx.set_source_rgba(*hex_rgba("#5C6470"))
    ctx.rectangle(x0 - 22, y0 + h - 4, w + 44, 24)
    ctx.fill()


def draw_pendulum_clock(ctx, cx, cy, hour, minute, t, scale=1.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(scale, scale)

    # Swinging pendulum
    pend_ang = math.sin(t * math.pi * 1.0) * 0.18
    ctx.save()
    ctx.translate(0, 120)
    ctx.rotate(pend_ang)
    ctx.set_source_rgba(*hex_rgba("#D4A338"))
    ctx.set_line_width(7.0)
    ctx.move_to(0, 0)
    ctx.line_to(0, 220)
    ctx.stroke()
    ctx.arc(0, 232, 26, 0, math.tau)
    ctx.fill()
    ctx.restore()

    # Clock bezel & face
    ctx.arc(0, 0, 175, 0, math.tau)
    ctx.set_source_rgba(*hex_rgba("#4A2B18"))
    ctx.fill()
    ctx.arc(0, 0, 152, 0, math.tau)
    ctx.set_source_rgba(*hex_rgba("#EDE4D3"))
    ctx.fill()

    # Tick marks
    ctx.set_source_rgba(*hex_rgba("#1A1412"))
    for i in range(12):
        a = (i / 12.0) * math.tau - math.pi / 2
        ctx.set_line_width(6.0 if i % 3 == 0 else 3.0)
        ctx.move_to(math.cos(a) * 124, math.sin(a) * 124)
        ctx.line_to(math.cos(a) * 142, math.sin(a) * 142)
        ctx.stroke()

    # Hour & Minute hands
    m_ang = (minute / 60.0) * math.tau - math.pi / 2
    h_ang = (((hour % 12) + minute / 60.0) / 12.0) * math.tau - math.pi / 2
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(9.0)
    ctx.move_to(0, 0)
    ctx.line_to(math.cos(h_ang) * 78, math.sin(h_ang) * 78)
    ctx.stroke()
    ctx.set_line_width(6.0)
    ctx.move_to(0, 0)
    ctx.line_to(math.cos(m_ang) * 116, math.sin(m_ang) * 116)
    ctx.stroke()
    ctx.arc(0, 0, 10, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_callout_text(ctx, text, x, y, size=76, color_hex="#FFFFFF", angle_deg=-5.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.radians(angle_deg))
    ctx.select_font_face("Noto Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    tw, th = _text_size(ctx, text)
    tx, ty = -tw / 2, th / 2
    # Heavy black comic outline
    ctx.move_to(tx, ty)
    ctx.text_path(text)
    ctx.set_source_rgba(0, 0, 0, 0.95)
    ctx.set_line_width(12.0)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*hex_rgba(color_hex))
    ctx.fill()
    ctx.restore()


def draw_chapter_card(ctx, w, h, prev_label, teaser_line, next_title, progress):
    draw_radial_spotlight(ctx, w, h, w / 2, h / 2, inner_hex="#330B0E", outer_hex="#070507", radius=780)
    ctx.select_font_face("Noto Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)

    if prev_label:
        ctx.set_font_size(26)
        a = ease_out(min(1.0, progress * 3.0))
        ctx.set_source_rgba(0.82, 0.78, 0.78, a * 0.75)
        tw, _th = _text_size(ctx, prev_label)
        ctx.move_to(w / 2 - tw / 2, h * 0.36)
        ctx.show_text(prev_label)

    if teaser_line and progress > 0.2:
        ctx.set_font_size(34)
        a = ease_out(min(1.0, (progress - 0.2) * 3.0))
        ctx.set_source_rgba(0.95, 0.95, 0.95, a)
        tw, _th = _text_size(ctx, teaser_line)
        ctx.move_to(w / 2 - tw / 2, h * 0.45)
        ctx.show_text(teaser_line)

    if next_title and progress > 0.42:
        ctx.set_font_size(64)
        a = ease_out(min(1.0, (progress - 0.42) * 3.2))
        ctx.set_source_rgba(*hex_rgba("#E63946", a))
        tw, _th = _text_size(ctx, next_title)
        ctx.move_to(w / 2 - tw / 2, h * 0.58)
        ctx.show_text(next_title)


# ============================================================================
# 7. FAST FFMPEG STREAMING PIPE RENDERER (1080P 30FPS, ZERO TEMP FRAME BLOAT)
# ============================================================================
def _ff_escape_filter_path(path_str):
    """Escape a filesystem path for safe embedding inside an FFmpeg -vf filter string."""
    s = str(path_str).replace("\\", "\\\\")
    for ch in (":", "'", ",", ";", "[", "]"):
        s = s.replace(ch, "\\" + ch)
    return s


class FFmpegPipeRenderer:
    def __init__(
        self,
        output_mp4,
        width=1920,
        height=1080,
        fps=30,
        audio_file=None,
        ass_file=None,
        fonts_dir=None,
        gpu_id=None,
        encoder=None,
        nvenc_preset="p4",
        ffmpeg_bin=None,
        cpu_threads=None,
    ):
        self.width = width
        self.height = height
        self.fps = fps
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        self.ctx = cairo.Context(self.surface)

        exe = ffmpeg_bin or _resolve_ffmpeg()
        enc = encoder or os.environ.get("HORROR_ENCODER", "libx264")
        fdir = fonts_dir or os.environ.get("HORROR_FONTS_DIR")

        cmd = [
            exe, "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgra",
            "-s", f"{width}x{height}",
            "-r", str(fps),
            "-i", "pipe:0",
        ]
        if audio_file:
            cmd += ["-i", audio_file]

        vf_parts = []
        if ass_file:
            esc_ass = _ff_escape_filter_path(ass_file)
            if fdir and os.path.isdir(fdir):
                esc_fdir = _ff_escape_filter_path(fdir)
                vf_parts.append(f"ass=filename='{esc_ass}':fontsdir='{esc_fdir}'")
            else:
                vf_parts.append(f"ass=filename='{esc_ass}'")

        env = os.environ.copy()
        if enc == "h264_nvenc":
            if gpu_id is not None:
                env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
            vf_parts.append("format=yuv420p")
            cmd += ["-vf", ",".join(vf_parts)]
            cmd += [
                "-c:v", "h264_nvenc",
                "-gpu", "0",
                "-preset", str(nvenc_preset),
                "-rc", "vbr",
                "-cq", "20",
                "-b:v", "0",
                "-profile:v", "high",
                "-pix_fmt", "yuv420p",
            ]
        else:
            if vf_parts:
                cmd += ["-vf", ",".join(vf_parts)]
            cmd += [
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "20",
                "-pix_fmt", "yuv420p",
            ]
            if cpu_threads:
                cmd += ["-threads", str(int(cpu_threads))]

        if audio_file:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-movflags", "+faststart", output_mp4]

        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, env=env)

    def push_frame(self):
        self.surface.flush()
        self.proc.stdin.write(self.surface.get_data())

    def close(self):
        if self.proc.stdin and not self.proc.stdin.closed:
            self.proc.stdin.close()
        err = b""
        if self.proc.stderr:
            err = self.proc.stderr.read()
            self.proc.stderr.close()
        ret = self.proc.wait()
        if ret != 0:
            msg = err.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"FFmpeg exited with code {ret}: {msg[-600:]}")


# ============================================================================
# 8. CAMERA 2D (AUTO-CLAMPED WIDE-STAGE PANNING, ZOOMING & OTS FRAMING)
# ============================================================================
class Camera2D:
    """Smooth 2D virtual camera with automatic stage-edge clamping (zero black edge gaps)."""
    def __init__(
        self, view_w=1920, view_h=1080, x=960.0, y=540.0, zoom=1.0,
        shake_x=0.0, shake_y=0.0, stage_w=2800, stage_h=1080
    ):
        self.view_w = view_w
        self.view_h = view_h
        self.x = x
        self.y = y
        self.zoom = max(0.5, zoom)
        self.shake_x = shake_x
        self.shake_y = shake_y
        self.stage_w = stage_w
        self.stage_h = stage_h
        self.clamp()

    def clamp(self):
        if self.stage_w:
            min_zoom_w = self.view_w / float(self.stage_w)
            if self.zoom < min_zoom_w:
                self.zoom = min_zoom_w
            half_w = (self.view_w / 2.0) / self.zoom
            self.x = max(half_w, min(self.stage_w - half_w, self.x))
        if self.stage_h:
            min_zoom_h = self.view_h / float(self.stage_h)
            if self.zoom < min_zoom_h:
                self.zoom = min_zoom_h
            half_h = (self.view_h / 2.0) / self.zoom
            self.y = max(half_h, min(self.stage_h - half_h, self.y))
        return self

    def pan_to(self, x0, y0, x1, y1, progress, z0=1.0, z1=1.0):
        p = ease_in_out(progress)
        self.x = lerp(x0, x1, p)
        self.y = lerp(y0, y1, p)
        self.zoom = max(0.5, lerp(z0, z1, p))
        return self.clamp()

    def apply(self, ctx):
        self.clamp()
        ctx.save()
        ctx.translate(self.view_w / 2.0 + self.shake_x, self.view_h / 2.0 + self.shake_y)
        ctx.scale(self.zoom, self.zoom)
        ctx.translate(-self.x, -self.y)

    def restore(self, ctx):
        ctx.restore()


# ============================================================================
# 9. TEXTURED WALL GRAIN, WOOD GRAIN & DIRECTIONAL DROP SHADOWS (STYLE B PRO)
# ============================================================================
_WALL_TEX_CACHE = {}


def draw_wall_texture(ctx, x, y, w, h, seed=1, alpha=0.07):
    """Subtle procedural plaster grain, hairline cracks, and damp stains for Indian room walls."""
    iw, ih = max(1, int(round(w))), max(1, int(round(h)))
    key = (iw, ih, int(seed), round(float(alpha), 4))
    surf = _WALL_TEX_CACHE.get(key)
    if surf is None:
        if len(_WALL_TEX_CACHE) >= 32:
            _WALL_TEX_CACHE.clear()
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, iw, ih)
        tctx = cairo.Context(surf)
        for i in range(20):
            s = (i * 7919 + seed * 104729) % 100000
            wx = (s % 1000) / 1000.0 * w
            wy = ((s * 3) % 1000) / 1000.0 * h
            rad = 95 + (s % 190)
            pat = cairo.RadialGradient(wx, wy, 10, wx, wy, rad)
            pat.add_color_stop_rgba(0.0, 0.05, 0.04, 0.03, alpha * 1.45)
            pat.add_color_stop_rgba(1.0, 0.05, 0.04, 0.03, 0.0)
            tctx.set_source(pat)
            tctx.arc(wx, wy, rad, 0, math.tau)
            tctx.fill()

        for i in range(150):
            s = (i * 4999 + seed * 31337) % 100000
            px = (s % 1000) / 1000.0 * w
            py = ((s * 13) % 1000) / 1000.0 * h
            sz = 1.2 + (i % 3) * 0.9
            if i % 2 == 0:
                tctx.set_source_rgba(0.04, 0.03, 0.02, alpha * 1.15)
            else:
                tctx.set_source_rgba(0.95, 0.90, 0.80, alpha * 0.65)
            tctx.arc(px, py, sz, 0, math.tau)
            tctx.fill()
        surf.flush()
        _WALL_TEX_CACHE[key] = surf

    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.set_source_surface(surf, x, y)
    ctx.paint()
    ctx.restore()


def _draw_wood_grain(ctx, x, y, w, h, horizontal=True, alpha=0.14):
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.set_source_rgba(0.05, 0.03, 0.02, alpha)
    ctx.set_line_width(1.8)
    if horizontal:
        for gy in range(int(y + 10), int(y + h), 14):
            ctx.move_to(x, gy)
            ctx.curve_to(x + w * 0.33, gy + 3, x + w * 0.66, gy - 3, x + w, gy)
            ctx.stroke()
    else:
        for gx in range(int(x + 12), int(x + w), 18):
            ctx.move_to(gx, y)
            ctx.curve_to(gx + 3, y + h * 0.35, gx - 3, y + h * 0.7, gx, y + h)
            ctx.stroke()
    ctx.restore()


def _draw_floor_seam(ctx, w, floor_y):
    """Baseboard trim + ambient occlusion shadow separating wall and floor cleanly."""
    ctx.set_source_rgba(0.08, 0.06, 0.05, 0.85)
    ctx.rectangle(0, floor_y - 16, w, 16)
    ctx.fill()
    pat = cairo.LinearGradient(0, floor_y - 45, 0, floor_y + 55)
    pat.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
    pat.add_color_stop_rgba(0.45, 0.0, 0.0, 0.0, 0.32)
    pat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(pat)
    ctx.rectangle(0, floor_y - 45, w, 100)
    ctx.fill()


def draw_wall_shadow(ctx, cx, bottom_y, height=380, width=120, offset_x=32, alpha=0.28):
    """Grounded directional silhouette drop shadow cast behind a puppet onto wall & floor."""
    ctx.save()
    ctx.save()
    ctx.translate(cx + offset_x * 0.35, bottom_y)
    ctx.scale(1.0, 0.22)
    pat = cairo.RadialGradient(0, 0, 8, 0, 0, width * 0.95)
    pat.add_color_stop_rgba(0.0, 0.02, 0.02, 0.03, alpha * 1.35)
    pat.add_color_stop_rgba(1.0, 0.02, 0.02, 0.03, 0.0)
    ctx.set_source(pat)
    ctx.arc(0, 0, width * 0.95, 0, math.tau)
    ctx.fill()
    ctx.restore()

    pat_w = cairo.LinearGradient(cx + offset_x, bottom_y - height, cx + offset_x, bottom_y)
    pat_w.add_color_stop_rgba(0.0, 0.03, 0.02, 0.03, alpha * 0.55)
    pat_w.add_color_stop_rgba(1.0, 0.03, 0.02, 0.03, alpha)
    ctx.set_source(pat_w)
    ctx.move_to(cx + offset_x - width * 0.42, bottom_y)
    ctx.curve_to(
        cx + offset_x - width * 0.55, bottom_y - height * 0.45,
        cx + offset_x - width * 0.38, bottom_y - height * 0.78,
        cx + offset_x, bottom_y - height
    )
    ctx.curve_to(
        cx + offset_x + width * 0.38, bottom_y - height * 0.78,
        cx + offset_x + width * 0.55, bottom_y - height * 0.45,
        cx + offset_x + width * 0.42, bottom_y
    )
    ctx.close_path()
    ctx.fill()
    ctx.restore()


# ============================================================================
# 10. TEXTURED INDIAN ROOM SETS (STYLE B PRO: KITCHEN, COURTYARD, DINING, BEDROOM)
# ============================================================================
def _ink_rect(ctx, x, y, w, h, fill_hex, lw=3.0, alpha=1.0):
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(*hex_rgba(fill_hex, alpha))
    ctx.fill_preserve()
    if lw > 0:
        ctx.set_source_rgba(0.07, 0.06, 0.06, 0.92)
        ctx.set_line_width(lw)
        ctx.stroke()
    else:
        ctx.new_path()


def draw_indian_kitchen_room(ctx, w=2800, h=1080, t=0.0, night=True):
    """Textured Indian home kitchen with backsplash tiles, steel rack, stove, boiling pot & warm bulb."""
    wall_top = "#241E1C" if night else "#6B5E52"
    wall_bot = "#181312" if night else "#52463C"
    pat = cairo.LinearGradient(0, 0, 0, h)
    pat.add_color_stop_rgba(0.0, *hex_rgba(wall_top))
    pat.add_color_stop_rgba(0.75, *hex_rgba(wall_bot))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#100D0D"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    draw_wall_texture(ctx, 0, 0, w, int(h * 0.72), seed=11, alpha=0.08)

    # Tiled backsplash strip
    tile_y0, tile_h = 340, 290
    ctx.set_source_rgba(*hex_rgba("#38312D" if night else "#8A7E74", 0.78))
    ctx.rectangle(0, tile_y0, w, tile_h)
    ctx.fill()
    ctx.set_source_rgba(0.08, 0.07, 0.07, 0.45)
    ctx.set_line_width(2.0)
    for tx in range(0, w + 90, 90):
        ctx.move_to(tx, tile_y0)
        ctx.line_to(tx, tile_y0 + tile_h)
        ctx.stroke()
    for ty in range(tile_y0, tile_y0 + tile_h + 72, 72):
        ctx.move_to(0, ty)
        ctx.line_to(w, ty)
        ctx.stroke()

    # Overhead hanging kitchen bulb + warm cone
    bulb_x = w * 0.42
    ctx.set_source_rgba(0.08, 0.08, 0.08, 1.0)
    ctx.set_line_width(4.0)
    ctx.move_to(bulb_x, 0)
    ctx.line_to(bulb_x, 125)
    ctx.stroke()
    flicker = 1.0 + 0.03 * math.sin(t * 13.0)
    gpat = cairo.RadialGradient(bulb_x, 145, 10, bulb_x, 380, 700 * flicker)
    gpat.add_color_stop_rgba(0.0, 1.0, 0.84, 0.52, 0.42)
    gpat.add_color_stop_rgba(0.55, 0.95, 0.65, 0.30, 0.14)
    gpat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(gpat)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()
    ctx.arc(bulb_x, 142, 16, 0, math.tau)
    ctx.set_source_rgba(1.0, 0.94, 0.72, 0.95)
    ctx.fill()

    # Wooden masala shelf + jars
    _ink_rect(ctx, 180, 260, 560, 22, "#4B301E", lw=3.0)
    _draw_wood_grain(ctx, 180, 260, 560, 22, horizontal=True)
    jar_colors = ["#8F3D2E", "#C98A2B", "#4B6B4A", "#9E6B47", "#B84B39"]
    for idx, jc in enumerate(jar_colors):
        jx = 215 + idx * 96
        _ink_rect(ctx, jx, 198, 56, 62, jc, lw=2.8)
        _ink_rect(ctx, jx - 4, 186, 64, 14, "#2C2420", lw=2.5)

    # Steel Bartan Stand (utensil rack with plates)
    _ink_rect(ctx, 1420, 160, 480, 250, "#4E555E", lw=3.5, alpha=0.88)
    for px in range(1455, 1870, 52):
        ctx.arc(px, 235, 34, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba("#9AA3AD", 0.88))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 2.5)
    for bx in range(1460, 1860, 74):
        _ink_rect(ctx, bx, 330, 46, 56, "#86909B", lw=2.5)

    draw_night_window(ctx, 2340, 320, 360, 320, t, red_eyes_alpha=0.0)

    # Granite Counter Slab + Wood-Grained Lower Cabinets
    _ink_rect(ctx, 0, 630, w, 38, "#1E2126", lw=3.5)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
    ctx.rectangle(0, 633, w, 5)
    ctx.fill()
    _ink_rect(ctx, 0, 668, w, h - 668, "#2B1E18", lw=3.5)
    for cx in range(120, w, 340):
        _ink_rect(ctx, cx, 695, 290, 330, "#38271F", lw=3.0)
        _draw_wood_grain(ctx, cx, 695, 290, 330, horizontal=False, alpha=0.14)
        ctx.arc(cx + 250, 845, 9, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba("#9A8B7A"))
        ctx.fill()

    # 2-Burner Gas Stove + Boiling Patila with animated steam
    _ink_rect(ctx, 740, 588, 420, 42, "#6C737D", lw=3.0)
    fl = 1.0 + 0.12 * math.sin(t * 16.0)
    ctx.set_source_rgba(0.25, 0.65, 1.0, 0.85)
    ctx.arc(860, 584, 24 * fl, math.pi, 0)
    ctx.fill()
    _ink_rect(ctx, 795, 496, 130, 88, "#8F99A3", lw=3.2)
    for i in range(3):
        sy = 485 - ((t * 48 + i * 42) % 130)
        sx = 835 + i * 24 + math.sin(t * 2.5 + i) * 12
        sa = max(0.0, 0.32 * (1.0 - (485 - sy) / 130.0))
        ctx.set_source_rgba(0.90, 0.92, 0.96, sa)
        ctx.arc(sx, sy, 14 + (485 - sy) * 0.08, 0, math.tau)
        ctx.fill()


def draw_indian_courtyard(ctx, w=2800, h=1080, t=0.0, night=True):
    """Textured Indian aangan (courtyard) with night sky, swaying neem tree, charpai, tulsi diya & doorway."""
    pat = cairo.LinearGradient(0, 0, 0, 540)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#090E1F" if night else "#5E7B9C"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#18223A" if night else "#9BB2C7"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, 540)
    ctx.fill()

    # Full moon + soft lunar halo
    mhalo = cairo.RadialGradient(w * 0.72, 165, 40, w * 0.72, 165, 220)
    mhalo.add_color_stop_rgba(0.0, 0.82, 0.88, 1.0, 0.28)
    mhalo.add_color_stop_rgba(1.0, 0.82, 0.88, 1.0, 0.0)
    ctx.set_source(mhalo)
    ctx.arc(w * 0.72, 165, 220, 0, math.tau)
    ctx.fill()
    ctx.arc(w * 0.72, 165, 68, 0, math.tau)
    ctx.set_source_rgba(*hex_rgba("#DDE6F5", 0.92))
    ctx.fill()

    # Swaying neem tree silhouette behind compound wall
    sway = math.sin(t * 1.2) * 10.0
    ctx.set_source_rgba(*hex_rgba("#0B1018", 0.95))
    ctx.rectangle(1780, 180, 52, 320)
    ctx.fill()
    for ox, oy, r in [(1740, 180, 118), (1850, 150, 134), (1950, 210, 102), (1665, 240, 94)]:
        ctx.arc(ox + sway, oy, r, 0, math.tau)
        ctx.fill()

    # Compound plastered wall + coping ledge
    _ink_rect(ctx, 0, 360, w, 360, "#3D322B" if night else "#8E7A69", lw=4.0)
    _ink_rect(ctx, 0, 348, w, 18, "#4D4037" if night else "#9C8977", lw=3.0)
    draw_wall_texture(ctx, 0, 360, w, 360, seed=23, alpha=0.09)

    # Courtyard floor (flagstone / cement aangan)
    _ink_rect(ctx, 0, 720, w, h - 720, "#231E1C" if night else "#6B6058", lw=3.5)
    _draw_floor_seam(ctx, w, 720)
    ctx.set_source_rgba(0.06, 0.05, 0.05, 0.35)
    ctx.set_line_width(2.2)
    for fx in range(0, w, 240):
        ctx.move_to(fx, 720)
        ctx.line_to(fx - 90, h)
        ctx.stroke()

    # Arched wooden verandah doorway (left) with wood grain
    _ink_rect(ctx, 220, 310, 280, 410, "#2D1C12", lw=4.0)
    _ink_rect(ctx, 250, 340, 220, 380, "#1E130D", lw=3.5)
    _draw_wood_grain(ctx, 250, 340, 220, 380, horizontal=False, alpha=0.22)

    # Tulsi pot + flickering evening diya
    _ink_rect(ctx, 1260, 585, 120, 135, "#783E2A", lw=3.5)
    _ink_rect(ctx, 1245, 565, 150, 24, "#8E4B32", lw=3.5)
    ctx.set_source_rgba(*hex_rgba("#234229"))
    for lx, ly in [(1320, 535), (1295, 548), (1345, 548), (1320, 515)]:
        ctx.arc(lx + sway * 0.25, ly, 24, 0, math.tau)
        ctx.fill()
    draw_flickering_diya(ctx, 1320, 565, t, scale=0.85, ink_outline=True)

    # Woven wooden Charpai (cot)
    _ink_rect(ctx, 1860, 680, 480, 36, "#5C3A21", lw=3.5)
    _draw_wood_grain(ctx, 1860, 680, 480, 36, horizontal=True)
    for leg_x in (1880, 2305):
        _ink_rect(ctx, leg_x, 716, 22, 120, "#4A2E1A", lw=3.2)


def draw_indian_dining_room(ctx, w=2800, h=1080, t=0.0, night=True, layer="all"):
    """
    Textured Indian dining room with foreground/background layering!
    Use layer="bg" -> draw seated/standing puppets -> layer="fg" so characters sit BEHIND the table.
    """
    if layer in ("all", "bg"):
        _ink_rect(ctx, 0, 0, w, 740, "#2D2520" if night else "#7A6B5C", lw=0.0)
        draw_wall_texture(ctx, 0, 0, w, 740, seed=37, alpha=0.08)
        _ink_rect(ctx, 0, 740, w, h - 740, "#1B1614", lw=3.5)
        _draw_floor_seam(ctx, w, 740)

        # Warm overhead dining pendant lamp
        lx = w * 0.5
        ctx.set_source_rgba(0.08, 0.08, 0.08, 1.0)
        ctx.set_line_width(4.0)
        ctx.move_to(lx, 0)
        ctx.line_to(lx, 170)
        ctx.stroke()
        ctx.move_to(lx - 64, 210)
        ctx.line_to(lx - 22, 165)
        ctx.line_to(lx + 22, 165)
        ctx.line_to(lx + 64, 210)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#4A2E20"))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 3.5)

        lpat = cairo.RadialGradient(lx, 220, 15, lx, 520, 840)
        lpat.add_color_stop_rgba(0.0, 1.0, 0.85, 0.52, 0.42)
        lpat.add_color_stop_rgba(0.6, 0.95, 0.68, 0.32, 0.14)
        lpat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
        ctx.set_source(lpat)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()

        # Framed wall photo & wall clock
        _ink_rect(ctx, 640, 200, 170, 210, "#4B3220", lw=3.5)
        _ink_rect(ctx, 660, 220, 130, 170, "#5C544B", lw=2.5)
        draw_pendulum_clock(ctx, 2080, 290, 10, 45, t, scale=0.68)

    if layer in ("all", "fg"):
        # Wooden Dining Table (foreground layer so puppets sit/stand cleanly behind it)
        _ink_rect(ctx, 620, 690, 1560, 46, "#4E301D", lw=4.0)
        _draw_wood_grain(ctx, 620, 690, 1560, 46, horizontal=True, alpha=0.18)
        ctx.set_source_rgba(1.0, 0.92, 0.78, 0.12)
        ctx.rectangle(624, 694, 1552, 6)
        ctx.fill()
        for tx in (690, 2080):
            _ink_rect(ctx, tx, 736, 36, 320, "#3A2214", lw=3.5)
        for plate_x in (920, 1400, 1860):
            ctx.save()
            ctx.translate(plate_x, 686)
            ctx.scale(1.0, 0.25)
            ctx.arc(0, 0, 74, 0, math.tau)
            ctx.set_source_rgba(*hex_rgba("#9CA6B0"))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, True, 3.0)
            ctx.restore()
        _ink_rect(ctx, 1560, 608, 46, 82, "#A4AEB8", lw=3.0)


def draw_indian_bedroom(ctx, w=2800, h=1080, t=0.0, night=True):
    """Textured Indian bedroom with wooden bed, pillow folds, moonlight window beam, curtain & bedside lamp."""
    _ink_rect(ctx, 0, 0, w, 760, "#1B1E28" if night else "#6B6770", lw=0.0)
    draw_wall_texture(ctx, 0, 0, w, 760, seed=53, alpha=0.09)
    _ink_rect(ctx, 0, 760, w, h - 760, "#141318", lw=3.5)
    _draw_floor_seam(ctx, w, 760)

    # Night window + swaying side curtain + angled moonlight shaft
    draw_night_window(ctx, 1980, 320, 380, 340, t, red_eyes_alpha=0.0)
    sway_c = math.sin(t * 1.6) * 8.0
    ctx.move_to(1775, 145)
    ctx.line_to(1855, 145)
    ctx.curve_to(1845 + sway_c, 360, 1870 + sway_c, 520, 1840 + sway_c, 640)
    ctx.line_to(1770 + sway_c * 0.5, 640)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#4A3B48", 0.92))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, True, 3.0)

    mpat = cairo.LinearGradient(1980, 260, 1460, 960)
    mpat.add_color_stop_rgba(0.0, 0.72, 0.84, 1.0, 0.16)
    mpat.add_color_stop_rgba(1.0, 0.72, 0.84, 1.0, 0.0)
    ctx.set_source(mpat)
    ctx.move_to(1790, 490)
    ctx.line_to(2170, 490)
    ctx.line_to(1840, 1080)
    ctx.line_to(1220, 1080)
    ctx.close_path()
    ctx.fill()

    # Wooden bed headboard (with wood grain) + mattress + quilt + pillows
    _ink_rect(ctx, 480, 470, 560, 220, "#432818", lw=4.0)
    _draw_wood_grain(ctx, 480, 470, 560, 220, horizontal=True, alpha=0.2)
    _ink_rect(ctx, 440, 670, 820, 145, "#6E3538", lw=3.8)
    # Quilt fold highlight
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
    ctx.rectangle(444, 674, 812, 18)
    ctx.fill()
    for px in (510, 730):
        _ink_rect(ctx, px, 620, 190, 62, "#C9C0B5", lw=3.0)
        ctx.set_source_rgba(0, 0, 0, 0.16)
        ctx.set_line_width(2.2)
        ctx.move_to(px + 25, 650)
        ctx.curve_to(px + 75, 660, px + 115, 660, px + 165, 650)
        ctx.stroke()

    # Bedside table + dim warm lamp
    _ink_rect(ctx, 1320, 640, 180, 180, "#3C2416", lw=3.5)
    _draw_wood_grain(ctx, 1320, 640, 180, 180, horizontal=True)
    _ink_rect(ctx, 1396, 560, 24, 80, "#5B4A3E", lw=3.0)
    ctx.move_to(1360, 560)
    ctx.line_to(1382, 495)
    ctx.line_to(1434, 495)
    ctx.line_to(1456, 560)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#C89B54"))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, True, 3.0)
    lpat = cairo.RadialGradient(1408, 540, 10, 1408, 540, 320)
    lpat.add_color_stop_rgba(0.0, 1.0, 0.80, 0.42, 0.38)
    lpat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(lpat)
    ctx.arc(1408, 540, 320, 0, math.tau)
    ctx.fill()


# ============================================================================
# 11. STYLE B PRO: FULL-BODY 3/4 SIDE-ANGLED ORGANIC ARTICULATED PUPPET RIG
# ============================================================================
def _shade_hex(hex_str, factor=0.85):
    """Multiply RGB channels of a hex color by factor, clamped to [0, 255]."""
    h = (hex_str or "#808080").lstrip("#")
    if len(h) < 6:
        return "#808080"
    r = max(0, min(255, int(int(h[0:2], 16) * factor)))
    g = max(0, min(255, int(int(h[2:4], 16) * factor)))
    b = max(0, min(255, int(int(h[4:6], 16) * factor)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _draw_held_prop(ctx, prop, world_arm_rad, t=0.0, prop_swing=0.0):
    """Draw a prop in the palm with gravity-aligned glass and a damped, inertial hanging bag."""
    if prop == "ladle":
        ctx.save()
        ctx.set_source_rgba(*hex_rgba("#9AA4B0"))
        ctx.set_line_width(4.8)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-2, 10)
        ctx.line_to(56, 20)
        ctx.stroke()
        ctx.arc(63, 22, 11, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba("#AEB8C4"))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 2.4)
        ctx.restore()
    elif prop == "phone":
        ctx.save()
        ctx.translate(7, 7)
        ctx.rotate(-0.34)
        # Cool screen spill onto the gripping palm, kept restrained so it reads as light rather than a VFX flare.
        glow = cairo.RadialGradient(0, -7, 1, 0, -7, 28)
        glow.add_color_stop_rgba(0.0, 0.44, 0.76, 1.0, 0.32)
        glow.add_color_stop_rgba(1.0, 0.20, 0.52, 1.0, 0.0)
        ctx.set_source(glow)
        ctx.arc(0, -7, 28, 0, math.tau)
        ctx.fill()
        _ink_rect(ctx, -9, -24, 19, 37, "#161C26", lw=2.3)
        ctx.set_source_rgba(0.62, 0.86, 1.0, 0.95)
        ctx.rectangle(-6.5, -20, 14, 28)
        ctx.fill()
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.34)
        ctx.rectangle(-5, -18, 4, 23)
        ctx.fill()
        ctx.restore()
    elif prop == "diya":
        ctx.save()
        ctx.translate(10, 14)
        ctx.rotate(-world_arm_rad)
        draw_flickering_diya(ctx, 8, -2, t, scale=0.44, ink_outline=True)
        ctx.restore()
    elif prop == "plate":
        ctx.save()
        ctx.translate(18, 12)
        ctx.rotate(-world_arm_rad)
        ctx.scale(1.0, 0.28)
        ctx.arc(0, 0, 36, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba("#A6B0BA"))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 2.6)
        ctx.restore()
    elif prop == "lantern":
        ctx.save()
        ctx.translate(4, 14)
        ctx.rotate(-world_arm_rad)
        draw_swinging_lantern(ctx, 0, 4, t, scale=0.62, ink_outline=True)
        ctx.restore()
    elif prop == "chai":
        ctx.save()
        ctx.translate(6, 11)
        ctx.rotate(-world_arm_rad)  # glass stays upright under gravity
        ctx.move_to(-9, -18)
        ctx.line_to(11, -18)
        ctx.line_to(8.5, 10)
        ctx.line_to(-6.5, 10)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#D4E2EC", 0.58))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, True, 2.0)
        ctx.move_to(-7.2, -9)
        ctx.line_to(9.2, -9)
        ctx.line_to(7.5, 8.5)
        ctx.line_to(-5.5, 8.5)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#B86820", 0.95))
        ctx.fill()
        # Rim highlight
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.45)
        ctx.set_line_width(1.4)
        ctx.move_to(-8, -17.5)
        ctx.line_to(10, -17.5)
        ctx.stroke()
        # Fine, upward drifting steam in gravity space; the tea surface stays level while the wrist moves.
        steam_alpha = 0.28 + 0.10 * (0.5 + 0.5 * math.sin(t * 1.8))
        ctx.set_source_rgba(0.93, 0.88, 0.80, steam_alpha)
        ctx.set_line_width(1.35)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for si, sx in enumerate((-3.0, 3.0)):
            rise = (t * 16.0 + si * 9.0) % 20.0
            ctx.move_to(sx, -19 - rise)
            ctx.curve_to(sx - 4.0, -23 - rise, sx + 4.0, -27 - rise, sx, -31 - rise)
            ctx.stroke()
        ctx.restore()
    elif prop == "slip":
        ctx.save()
        ctx.translate(6, 12)
        ctx.rotate(-world_arm_rad - 0.16)
        _ink_rect(ctx, -2, -16, 38, 25, "#F3EDE0", lw=2.0)
        ctx.set_source_rgba(0.16, 0.14, 0.13, 0.78)
        ctx.set_line_width(1.6)
        for ly in (-9, -3, 3):
            ctx.move_to(4, ly)
            ctx.line_to(30 if ly < 0 else 22, ly)
            ctx.stroke()
        ctx.restore()
    elif prop == "bag":
        ctx.save()
        ctx.translate(2, 13)
        # Damped pendulum response lags the hand, then settles as movement stops.
        sway = _clamp(prop_swing, -0.34, 0.34) + math.sin(t * 2.65 + 0.4) * 0.035
        ctx.rotate(-world_arm_rad + sway)
        ctx.set_source_rgba(*hex_rgba("#232528"))
        ctx.set_line_width(3.0)
        ctx.move_to(-2, -1)
        ctx.line_to(-16, 24)
        ctx.move_to(2, -1)
        ctx.line_to(16, 24)
        ctx.stroke()
        _ink_rect(ctx, -36, 22, 72, 58, "#DF542C", lw=2.8)
        # Flap & reflective delivery stripe
        ctx.set_source_rgba(0, 0, 0, 0.16)
        ctx.rectangle(-36, 38, 72, 3)
        ctx.fill()
        ctx.set_source_rgba(*hex_rgba("#24272C"))
        ctx.rectangle(-36, 48, 72, 8)
        ctx.fill()
        ctx.set_source_rgba(0.92, 0.95, 0.98, 0.65)
        ctx.rectangle(-30, 50.5, 60, 3)
        ctx.fill()
        ctx.restore()
    elif prop == "box":
        ctx.save()
        ctx.translate(6, 12)
        ctx.rotate(-world_arm_rad)
        _ink_rect(ctx, -8, -26, 78, 46, "#3C424A", lw=2.8)
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.10)
        ctx.rectangle(-8, -26, 78, 7)
        ctx.fill()
        ctx.set_source_rgba(0.06, 0.06, 0.07, 0.9)
        ctx.set_line_width(2.2)
        ctx.move_to(-8, -9)
        ctx.line_to(70, -9)
        ctx.stroke()
        _ink_rect(ctx, 24, -14, 15, 11, "#949AA2", lw=1.8)
        ctx.restore()


def _draw_puppet_hand(ctx, skin, ink_lw=2.8, mode="relaxed", prop="none", world_arm_rad=0.0, t=0.0, prop_swing=0.0):
    """
    Anatomical 5-finger puppet hand in forearm-distal coordinates:
      +Y = wrist -> fingertips (distal), +X = radial (thumb/index), -X = ulnar (little finger).
    Supports 'relaxed', 'open', 'point', 'reach', and 2-layer wrapped 'grip' around held props.
    """
    sr, sg, sb, _ = hex_rgba(skin)
    flw = max(1.35, ink_lw * 0.52)
    plw = max(1.65, ink_lw * 0.68)

    def _digit(pts, w0, w1, shade=1.0):
        """Tapered curved finger/thumb capsule along 3 control points [(x0,y0), (x1,y1), (x2,y2)]."""
        (x0, y0), (x1, y1), (x2, y2) = pts
        dx1, dy1 = x1 - x0, y1 - y0
        l1 = max(1e-4, math.hypot(dx1, dy1))
        nx0, ny0 = -dy1 / l1, dx1 / l1

        dx2, dy2 = x2 - x1, y2 - y1
        l2 = max(1e-4, math.hypot(dx2, dy2))
        nx2, ny2 = -dy2 / l2, dx2 / l2
        tip_ang = math.atan2(dy2, dx2)

        nxm, nym = (nx0 + nx2) * 0.5, (ny0 + ny2) * 0.5
        lm = max(1e-4, math.hypot(nxm, nym))
        nxm, nym = nxm / lm, nym / lm
        wm = (w0 + w1) * 0.52

        ctx.move_to(x0 + nx0 * w0, y0 + ny0 * w0)
        ctx.curve_to(
            (x0 + x1) * 0.5 + nxm * wm, (y0 + y1) * 0.5 + nym * wm,
            (x1 + x2) * 0.5 + nxm * wm, (y1 + y2) * 0.5 + nym * wm,
            x2 + nx2 * w1, y2 + ny2 * w1,
        )
        ctx.arc(x2, y2, w1, tip_ang + math.pi * 0.5, tip_ang - math.pi * 0.5)
        ctx.curve_to(
            (x1 + x2) * 0.5 - nxm * wm, (y1 + y2) * 0.5 - nym * wm,
            (x0 + x1) * 0.5 - nxm * wm, (y0 + y1) * 0.5 - nym * wm,
            x0 - nx0 * w0, y0 - ny0 * w0,
        )
        ctx.close_path()
        ctx.set_source_rgba(min(1.0, sr * shade), min(1.0, sg * shade), min(1.0, sb * shade), 1.0)
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, flw)

    def _palm():
        ctx.move_to(-5.6, -1.5)
        ctx.curve_to(-7.0, 4.0, -6.8, 9.8, -5.0, 12.6)
        ctx.curve_to(-1.5, 14.2, 3.2, 14.2, 6.2, 12.2)
        ctx.curve_to(7.8, 8.8, 7.6, 3.5, 5.6, -1.5)
        ctx.close_path()
        ctx.set_source_rgba(sr, sg, sb, 1.0)
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, plw)
        # Subtle palmar crease
        ctx.set_source_rgba(sr * 0.55, sg * 0.46, sb * 0.42, 0.36)
        ctx.set_line_width(1.1)
        ctx.move_to(-2.5, 6.0)
        ctx.curve_to(0.5, 8.2, 3.2, 8.0, 5.0, 5.5)
        ctx.stroke()

    if prop != "none" or mode == "grip":
        # Palm sits behind the object; each grip has a different contact pattern instead of a generic fist.
        _palm()
        if prop != "none":
            _draw_held_prop(ctx, prop, world_arm_rad, t=t, prop_swing=prop_swing)
        if prop == "slip":
            # Pinch the paper at its top edge with thumb and index; other fingers stay softly curled.
            _digit([(-4.6, 11.0), (-2.8, 15.0), (0.0, 14.6)], 1.65, 1.28, 0.90)
            _digit([(-1.8, 12.0), (0.6, 16.0), (3.1, 15.0)], 1.80, 1.34, 0.94)
            _digit([(1.4, 12.2), (4.1, 16.2), (6.0, 14.8)], 1.82, 1.38, 0.98)
            _digit([(4.3, 4.0), (8.0, 8.4), (8.7, 13.0)], 2.15, 1.62, 1.02)
            _digit([(4.5, 10.8), (7.2, 12.0), (9.2, 10.8)], 1.55, 1.18, 1.02)
        elif prop == "phone":
            # Three fingers support the phone; thumb and index articulate along its side bezel.
            _digit([(-4.6, 11.0), (-3.1, 17.0), (0.2, 16.4)], 1.60, 1.30, 0.88)
            _digit([(-1.6, 11.8), (1.6, 17.5), (4.6, 16.3)], 1.82, 1.40, 0.94)
            _digit([(1.8, 11.8), (5.0, 17.0), (8.0, 15.3)], 1.85, 1.40, 0.98)
            _digit([(4.0, 4.0), (8.8, 7.2), (8.5, 12.0)], 2.10, 1.60, 1.02)
            _digit([(4.1, 10.0), (7.2, 11.6), (9.0, 10.2)], 1.55, 1.18, 1.02)
        else:
            curl_specs = [
                ([(-4.6, 11.2), (-2.0, 16.5), (2.2, 15.8)], 1.65, 1.35, 0.88),
                ([(-1.8, 12.0), (1.0, 18.0), (5.2, 16.8)],  1.85, 1.45, 0.92),
                ([(1.2, 12.2),  (4.0, 18.4), (8.0, 16.8)],  1.95, 1.50, 0.96),
                ([(4.0, 11.6),  (6.8, 17.4), (10.0, 15.5)], 1.85, 1.45, 1.00),
            ]
            for pts, w0, w1, sh in curl_specs:
                _digit(pts, w0, w1, sh)
            _digit([(4.2, 4.0), (9.6, 7.8), (8.6, 13.0)], 2.25, 1.75, 1.02)
        return

    if mode == "open":
        fingers = [
            ([(-4.8, 11.0), (-6.8, 16.2), (-8.2, 20.4)], 1.55, 1.20, 0.88),  # Little
            ([(-1.8, 12.0), (-2.6, 18.4), (-3.2, 23.8)], 1.75, 1.35, 0.93),  # Ring
            ([(1.4, 12.4),  (1.8, 19.2),  (2.0, 25.0)],  1.85, 1.40, 0.97),  # Middle
            ([(4.4, 11.6),  (6.0, 18.0),  (7.2, 23.4)],  1.75, 1.35, 1.00),  # Index
        ]
        for pts, w0, w1, sh in fingers:
            _digit(pts, w0, w1, sh)
        _palm()
        _digit([(4.8, 4.2), (9.8, 7.6), (13.2, 12.0)], 2.20, 1.65, 1.02)     # Abducted thumb
    elif mode == "point":
        # Curled little/ring/middle fingers
        curled = [
            ([(-4.6, 11.0), (-3.6, 15.2), (-0.8, 14.2)], 1.60, 1.35, 0.86),
            ([(-1.8, 11.8), (-0.8, 16.2), (2.0, 15.0)],  1.75, 1.45, 0.91),
            ([(1.2, 12.0),  (2.2, 16.6),  (4.8, 15.2)],  1.85, 1.48, 0.95),
        ]
        for pts, w0, w1, sh in curled:
            _digit(pts, w0, w1, sh)
        # Extended index finger
        _digit([(4.4, 11.2), (5.2, 18.4), (5.8, 25.4)], 1.85, 1.38, 1.00)
        _palm()
        # Thumb tucked over middle phalanges
        _digit([(4.6, 4.2), (8.2, 8.8), (5.6, 13.6)], 2.20, 1.68, 1.02)
    elif mode == "reach":
        fingers = [
            ([(-4.6, 11.0), (-4.2, 16.4), (-3.0, 20.8)], 1.55, 1.20, 0.88),
            ([(-1.6, 12.0), (-0.8, 18.4), (0.6, 23.8)],  1.75, 1.35, 0.93),
            ([(1.4, 12.4),  (2.4, 19.2),  (4.0, 24.8)],  1.85, 1.40, 0.97),
            ([(4.4, 11.6),  (5.6, 18.2),  (7.2, 23.6)],  1.75, 1.35, 1.00),
        ]
        for pts, w0, w1, sh in fingers:
            _digit(pts, w0, w1, sh)
        _palm()
        _digit([(4.8, 4.2), (9.2, 8.2), (11.6, 13.4)], 2.20, 1.65, 1.02)
    elif mode == "gesture":
        # Soft conversational emphasis: relaxed fan with a naturally curled ring/little pair.
        _palm()
        _digit([(-4.6, 11.0), (-5.2, 15.5), (-4.8, 18.5)], 1.55, 1.22, 0.88)
        _digit([(-1.6, 11.8), (-1.8, 16.0), (0.0, 18.4)], 1.70, 1.30, 0.93)
        _digit([(1.6, 12.1), (2.6, 17.0), (4.1, 19.1)], 1.82, 1.36, 0.97)
        _digit([(4.2, 11.2), (6.1, 16.2), (8.0, 19.2)], 1.75, 1.32, 1.00)
        _digit([(4.7, 4.0), (9.0, 7.4), (10.2, 11.8)], 2.12, 1.58, 1.02)
    elif mode == "knees_clasp":
        # Curled, resting hand; fingers flex toward the palm instead of hanging stiffly.
        _palm()
        _digit([(-4.6, 11.0), (-3.1, 15.0), (-0.4, 14.2)], 1.55, 1.22, 0.88)
        _digit([(-1.7, 11.8), (0.4, 15.8), (3.3, 14.8)], 1.72, 1.30, 0.93)
        _digit([(1.4, 12.1), (4.0, 16.0), (6.6, 14.8)], 1.82, 1.36, 0.97)
        _digit([(4.2, 11.2), (6.5, 15.4), (8.8, 13.8)], 1.72, 1.30, 1.00)
        _digit([(4.8, 4.0), (8.5, 7.6), (7.4, 12.1)], 2.12, 1.58, 1.02)
    else:
        # 'relaxed' natural anatomical hand: gentle inward curve, distinct 4 fingers + thumb
        fingers = [
            ([(-4.6, 10.8), (-4.0, 15.4), (-2.4, 19.0)], 1.55, 1.22, 0.88),  # Little
            ([(-1.7, 11.8), (-0.8, 17.2), (0.8, 21.6)],  1.75, 1.34, 0.93),  # Ring
            ([(1.3, 12.2),  (2.2, 18.0),  (3.8, 22.8)],  1.85, 1.38, 0.97),  # Middle
            ([(4.3, 11.4),  (5.2, 17.0),  (6.6, 21.4)],  1.75, 1.34, 1.00),  # Index
        ]
        for pts, w0, w1, sh in fingers:
            _digit(pts, w0, w1, sh)
        _palm()
        _digit([(4.6, 3.8), (8.4, 8.6), (8.2, 14.4)], 2.15, 1.62, 1.02)      # Relaxed thumb


def _draw_two_segment_arm(
    ctx,
    sx,
    sy,
    upper_deg,
    fore_deg,
    skin,
    sleeve,
    ink_lw=3.2,
    prop="none",
    t=0.0,
    long_sleeve=True,
    cuff_color=None,
    hand_mode="relaxed",
    is_back=False,
    wrist_deg=0.0,
    prop_swing=0.0,
):
    """Organic 2-segment hinged arm with deltoid blend, forearm/sleeve taper, and 5-finger hand."""
    # The far arm sits in the torso's shadow, but it cannot simply be "the same colour,
    # darker": at these values the sleeve vanished into the torso and only the hand
    # remained, which read as a disembodied hand. Both the hue shift and the soft edge
    # below keep the far arm legible as an arm.
    arm_sleeve = _shade_hex(sleeve, 0.70) if is_back else sleeve
    arm_skin = _shade_hex(skin, 0.84) if is_back else skin
    arm_rim = _shade_hex(arm_sleeve, 1.22) if is_back else None

    ctx.save()
    ctx.translate(sx, sy)
    ctx.rotate(math.radians(upper_deg))

    # Shoulder joint: the upper arm is rooted on the joint and pushed ~11px down the
    # joint axis, so the deltoid meets the torso and cuff band instead of floating
    # beside it (the old arm started at the shoulder pivot with a splayed top edge,
    # which read as a hand hanging off the t-shirt). Radius + drift chosen so the arm
    # buries under the torso/cuff for every upper_deg the pose table can produce.
    ctx.arc(0, 0, 12.0, 0, math.tau)
    ctx.set_source_rgba(*hex_rgba(arm_sleeve))
    ctx.fill()
    ctx.restore()
    ctx.save()
    ctx.translate(sx, sy)
    ctx.rotate(math.radians(upper_deg))
    ctx.translate(0, 11.0)

    # Upper arm (deltoid -> elbow)
    ctx.move_to(-12.5, -2)
    ctx.curve_to(-13.8, 22, -11.8, 50, -9.8, 70)
    ctx.curve_to(-4.5, 75, 4.5, 75, 9.8, 70)
    ctx.curve_to(11.8, 50, 13.8, 22, 12.5, -2)
    ctx.curve_to(7.5, -11, -7.5, -11, -12.5, -2)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(arm_sleeve))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_lw > 0, ink_lw)
    if arm_rim:
        # Soft lit outer edge: the far sleeve must read as a separate limb against the
        # torso even in lineless style, where there is no black contour to help.
        ctx.set_source_rgba(*hex_rgba(arm_rim, 0.55))
        ctx.set_line_width(2.2)
        ctx.move_to(-12.0, 6)
        ctx.curve_to(-13.2, 24, -11.2, 50, -9.2, 66)
        ctx.stroke()

    # Elbow hinge -> Forearm
    ctx.translate(0, 68)
    ctx.rotate(math.radians(fore_deg))

    if long_sleeve:
        # Forearm covered by tailored jacket/shirt/kurta sleeve down to wrist cuff
        ctx.move_to(-11.4, -1)
        ctx.curve_to(-12.2, 20, -10.2, 45, -8.0, 63)
        ctx.line_to(8.0, 63)
        ctx.curve_to(10.2, 45, 12.2, 20, 11.4, -1)
        ctx.curve_to(6.0, -7, -6.0, -7, -11.4, -1)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(arm_sleeve))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, ink_lw)

        # Seamless elbow interior fill so upper-forearm sleeve has no robotic joint ring
        ctx.arc(0, -1, 8.6, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(arm_sleeve))
        ctx.fill()
        if abs(fore_deg) > 22:
            ctx.set_source_rgba(0, 0, 0, 0.20)
            ctx.set_line_width(1.5)
            ctx.move_to(2.5, -2)
            ctx.line_to(7.5, 1)
            ctx.stroke()

        # Wrist cuff band + exposed wrist skin
        if cuff_color:
            ctx.rectangle(-7.2, 57.5, 14.4, 5.5)
            ctx.set_source_rgba(*hex_rgba(_shade_hex(cuff_color, 0.86) if is_back else cuff_color, 0.92))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_lw > 0, max(1.6, ink_lw * 0.65))
        ctx.rectangle(-5.5, 63.0, 11.0, 4.5)
        ctx.set_source_rgba(*hex_rgba(arm_skin))
        ctx.fill()
    else:
        # Bare forearm with anatomical brachioradialis taper
        ctx.move_to(-10.8, -1)
        ctx.curve_to(-12.0, 18, -9.4, 44, -7.0, 66)
        ctx.line_to(7.0, 66)
        ctx.curve_to(9.4, 44, 12.0, 18, 10.8, -1)
        ctx.curve_to(5.6, -7, -5.6, -7, -10.8, -1)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(arm_skin))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, ink_lw)
        ctx.arc(0, -1, 7.8, 0, math.tau)
        ctx.set_source_rgba(*hex_rgba(arm_skin))
        ctx.fill()

    # Independent wrist lag keeps the hand soft while the elbow and shoulder decelerate.
    ctx.translate(0, 66.5)
    ctx.rotate(math.radians(wrist_deg))
    world_rad = math.radians(upper_deg + fore_deg + wrist_deg)
    _draw_puppet_hand(
        ctx,
        arm_skin,
        ink_lw=ink_lw,
        mode=hand_mode,
        prop=prop,
        world_arm_rad=world_rad,
        t=t,
        prop_swing=prop_swing,
    )
    ctx.restore()


def _draw_footwear_34(ctx, x, y, angle_deg, skin, shoe_hex="#231D1A", bare=False, sandal=False, ink_lw=2.8, shade=1.0):
    """Grounded 3/4 side-view shoe, sandal, or bare foot with heel at (-10, -8) and sole on y=0."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.radians(angle_deg))
    lw = max(1.8, ink_lw * 0.82)
    if bare:
        scol = _shade_hex(skin, shade)
        ctx.move_to(-9, -11)
        ctx.line_to(-10, -2)
        ctx.curve_to(-6, 0.5, 12, 0.5, 22, -1)
        ctx.curve_to(25, -3.5, 22, -7.5, 14, -8.5)
        ctx.curve_to(6, -9.5, 2, -11, -9, -11)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(scol))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, lw)
    elif sandal:
        scol = _shade_hex(skin, shade)
        ctx.move_to(-9, -11)
        ctx.line_to(-10, -3)
        ctx.line_to(21, -3)
        ctx.curve_to(23, -6, 18, -9, 10, -9.5)
        ctx.line_to(-9, -11)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(scol))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, lw * 0.85)
        # Sandal sole + strap
        ctx.rectangle(-11, -3.5, 34, 3.5)
        ctx.set_source_rgba(*hex_rgba(_shade_hex("#3A281E", shade)))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, lw * 0.75)
        ctx.set_source_rgba(*hex_rgba(_shade_hex("#4B3427", shade)))
        ctx.set_line_width(3.0)
        ctx.move_to(2, -9.5)
        ctx.line_to(9, -3.2)
        ctx.stroke()
    else:
        col = _shade_hex(shoe_hex, shade)
        # Sculpted sneaker/boot upper
        ctx.move_to(-11, -13)
        ctx.line_to(-12, -3.5)
        ctx.line_to(24, -3.5)
        ctx.curve_to(26, -7.5, 21, -11, 12, -11.5)
        ctx.curve_to(5, -12, 1, -14.5, -3, -14.5)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(col))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, lw)
        # Rubber sole
        ctx.rectangle(-12.5, -3.8, 37, 3.8)
        ctx.set_source_rgba(*hex_rgba(_shade_hex("#464A52", shade)))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_lw > 0, lw * 0.72)
    ctx.restore()


def _draw_two_segment_leg(
    ctx,
    hx,
    hy,
    thigh_deg,
    knee_deg,
    trouser_hex,
    skin,
    build_w=1.0,
    len_thigh=88.0,
    len_shin=88.0,
    foot_deg=0.0,
    bare_foot=False,
    sandal=False,
    ink_lw=3.2,
    is_back=False,
):
    """Articulated 2-segment leg (pelvis -> thigh -> knee hinge -> shin -> ankle -> grounded foot)."""
    shade = 0.82 if is_back else 1.0
    tcol = _shade_hex(trouser_hex, shade)
    w_hip = 14.5 * min(1.16, build_w)
    w_knee = 11.4 * min(1.14, build_w)
    w_ank = 9.0 * min(1.10, build_w)

    a1 = math.radians(thigh_deg)
    a2 = math.radians(thigh_deg + knee_deg)
    kx = hx + (-math.sin(a1)) * len_thigh
    ky = hy + math.cos(a1) * len_thigh
    ax = kx + (-math.sin(a2)) * len_shin
    ay = ky + math.cos(a2) * len_shin

    # Ankle skin/sock bridge before trouser cuff
    ctx.save()
    ctx.translate(ax, ay)
    ctx.rotate(a2)
    ctx.rectangle(-w_ank * 0.65, -4, w_ank * 1.3, 10)
    ctx.set_source_rgba(*hex_rgba(_shade_hex(skin if (bare_foot or sandal) else "#2B2E35", shade)))
    ctx.fill()
    ctx.restore()

    # Footwear anchored at (ax, ay + 9)
    _draw_footwear_34(
        ctx,
        ax + (-math.sin(a2)) * 8.0,
        ay + math.cos(a2) * 9.0,
        foot_deg,
        skin,
        bare=bare_foot,
        sandal=sandal,
        ink_lw=ink_lw,
        shade=shade,
    )

    # Thigh segment
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(a1)
    ctx.move_to(-w_hip, -2)
    ctx.curve_to(-w_hip * 1.02, len_thigh * 0.45, -w_knee * 1.05, len_thigh * 0.82, -w_knee, len_thigh + 2)
    ctx.arc(0, len_thigh, w_knee, math.pi, 0)
    ctx.curve_to(w_knee * 1.05, len_thigh * 0.82, w_hip * 1.02, len_thigh * 0.45, w_hip, -2)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(tcol))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_lw > 0, ink_lw)

    # Shin segment (pivoting from knee)
    ctx.translate(0, len_thigh)
    ctx.rotate(math.radians(knee_deg))
    ctx.move_to(-w_knee * 0.96, -2)
    ctx.curve_to(-w_knee, len_shin * 0.35, -w_ank * 1.06, len_shin * 0.78, -w_ank, len_shin)
    ctx.line_to(w_ank, len_shin)
    ctx.curve_to(w_ank * 1.06, len_shin * 0.78, w_knee, len_shin * 0.35, w_knee * 0.96, -2)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(tcol))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_lw > 0, ink_lw)

    # Seamless knee cap fill patch so thigh-shin stroke never cuts across the kneecap.
    # Fill-only and a touch larger than the shin top: the previous patch was drawn
    # under the shin's own stroke, leaving a visible seam/notch at every knee.
    ctx.new_path()
    ctx.arc(0, 0, w_knee * 1.04, 0, math.tau)
    ctx.set_source_rgba(*hex_rgba(tcol))
    ctx.fill()
    if knee_deg > 18:
        ctx.set_source_rgba(0, 0, 0, 0.22)
        ctx.set_line_width(1.6)
        ctx.move_to(-w_knee * 0.65, 2)
        ctx.line_to(0, -1)
        ctx.stroke()
    ctx.restore()


def _clamp(v, lo, hi):
    return max(lo, min(hi, float(v)))


def _sole_bottom_y(angle_deg, bare=False, sandal=False):
    """Lowest point of the drawn sole in the foot's rotated local coordinates."""
    a = math.radians(angle_deg)
    sa, ca = math.sin(a), math.cos(a)
    if bare:
        points = [(-10, -2), (-3, 0.0), (10, 0.5), (22, -1), (14, -8.5)]
    elif sandal:
        points = [(-11, -3.5), (23, -3.5), (23, 0), (-11, 0)]
    else:
        points = [(-12.5, -3.8), (24.5, -3.8), (24.5, 0), (-12.5, 0)]
    return max(sa * px + ca * py for px, py in points)


def _leg_sole_y(hx, hy, thigh_deg, knee_deg, foot_deg=0.0,
                len_thigh=86.0, len_shin=86.0, bare=False, sandal=False):
    """Return the shoe-sole height relative to the puppet origin for a two-bone leg."""
    a1 = math.radians(thigh_deg)
    a2 = math.radians(thigh_deg + knee_deg)
    kx = hx - math.sin(a1) * len_thigh
    ky = hy + math.cos(a1) * len_thigh
    ax = kx - math.sin(a2) * len_shin
    ay = ky + math.cos(a2) * len_shin
    foot_anchor_y = ay + math.cos(a2) * 9.0
    return foot_anchor_y + _sole_bottom_y(foot_deg, bare=bare, sandal=sandal)


def _solve_two_bone_angles(dx, dy, len_thigh=88.0, len_shin=88.0, knee_flex=8.0):
    """Stable two-bone inverse kinematics; angles are relative to the downward vertical."""
    r0 = math.hypot(dx, dy)
    r = _clamp(r0, abs(len_thigh - len_shin) + 1e-3, len_thigh + len_shin - 1e-3)
    cos_k = _clamp((r * r - len_thigh * len_thigh - len_shin * len_shin) /
                   (2.0 * len_thigh * len_shin), -1.0, 1.0)
    # Law of cosines sets the hinge angle required to reach the ankle exactly.
    knee = math.acos(cos_k)
    if knee_flex < 0.0:
        knee = -knee
    resultant = math.atan2(len_shin * math.sin(knee), len_thigh + len_shin * math.cos(knee))
    target = math.atan2(-dx, dy)
    thigh = target - resultant
    return math.degrees(thigh), math.degrees(knee)


def _walk_leg_target(phase, stride, phase_offset=0.0, move_sign=1.0, running=False):
    """Four-phase stance/swing foot path with a flat planted sole and heel/toe articulation."""
    stride = max(42.0, float(stride))
    progress = ((phase / math.tau) * stride + phase_offset * stride) % stride
    u = progress / stride
    stance = 0.45 if running else 0.62
    if u < stance:
        rel_x = stride * 0.5 - progress
        lift = 0.0
        if u < 0.09:
            foot_deg = -8.0 * (1.0 - u / 0.09)  # heel strike, then settle to flat
        elif u > stance - 0.18:
            toe = (u - (stance - 0.18)) / 0.18
            foot_deg = 16.0 * (toe * toe * (3.0 - 2.0 * toe))
        else:
            foot_deg = 0.0
        knee = 5.0 + (4.0 * u / stance)
    else:
        q = (u - stance) / (1.0 - stance)
        q_smooth = q * q * (3.0 - 2.0 * q)
        rel_start = stride * 0.5 - stance * stride
        rel_x = lerp(rel_start, stride * 0.5, q_smooth)
        lift = (34.0 if running else 22.0) * (math.sin(math.pi * q) ** 0.86)
        foot_deg = lerp(15.0 if running else 12.0, -8.0, q_smooth)
        knee = (26.0 if running else 14.0) + (38.0 if running else 24.0) * math.sin(math.pi * q)
    return move_sign * rel_x, lift, foot_deg, knee


def _grounded_walk_leg(ctx, hx, hip_y, x_target, lift, foot_deg, knee_hint,
                       trouser_hex, skin, build_w, bare_foot, sandal, ink_lw, is_back,
                       len_thigh=88.0, len_shin=88.0):
    """Solve the planted/swinging ankle from a foot target so the sole never slips or penetrates."""
    sole_y = -max(0.0, lift)
    a1 = 0.0
    knee = knee_hint
    for _ in range(4):
        a2 = math.radians(a1 + knee)
        ankle_x = x_target + math.sin(a2) * 8.0
        ankle_y = sole_y - math.cos(a2) * 9.0 - _sole_bottom_y(foot_deg, bare=bare_foot, sandal=sandal)
        a1, knee = _solve_two_bone_angles(ankle_x - hx, ankle_y - hip_y,
                                         len_thigh, len_shin, knee_hint)
    _draw_two_segment_leg(
        ctx, hx, hip_y, a1, knee, trouser_hex, skin, build_w=build_w,
        len_thigh=len_thigh, len_shin=len_shin, foot_deg=foot_deg,
        bare_foot=bare_foot, sandal=sandal, ink_lw=ink_lw, is_back=is_back,
    )


def _resolve_pose_rig(pose, posture, prop, talk_wave, walk_phase, t,
                      is_speaking=False, speech_amp=0.0, listener_react=0.0):
    """Return (back_u, back_f, front_u, front_f, back_hand, front_hand, auto_prop) for any pose."""
    back_hand = "relaxed"
    front_hand = "relaxed"
    auto_prop = prop

    if pose == "cooking":
        back_u, back_f = -26, -34
        front_u, front_f = -38 + math.sin(t * 4.5) * 8.0, -52 + math.cos(t * 4.5) * 10.0
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "ladle"
    elif pose == "arms_folded":
        back_u, back_f = 14, -84
        front_u, front_f = 10, -88
        back_hand, front_hand = "relaxed", "relaxed"
    elif pose == "pointing":
        back_u, back_f = 18, -14
        front_u, front_f = -72, -14
        front_hand = "point"
    elif pose == "blessing":
        back_u, back_f = 18, -14
        front_u, front_f = -54, -44
        front_hand = "open"
    elif pose == "holding_phone":
        back_u, back_f = 18, -14
        front_u, front_f = -26, -82
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "phone"
    elif pose == "holding_diya":
        back_u, back_f = 18, -14
        front_u, front_f = -34, -56
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "diya"
    elif pose == "scared_hands":
        back_u, back_f = 4, -110
        front_u, front_f = 10, -122
        back_hand, front_hand = "open", "open"
    elif pose == "throat":
        back_u, back_f = 18, -14
        front_u, front_f = 10, -158
        front_hand = "open"
    elif pose == "talking":
        if posture in ("sitting", "floor"):
            back_u, back_f = -8, -36 - talk_wave * 0.4
            front_u, front_f = -22 + talk_wave * 0.5, -56 - talk_wave * 0.9
        else:
            back_u, back_f = 16, -24 - talk_wave * 0.5
            front_u, front_f = -18 + talk_wave * 0.6, -54 - talk_wave
        back_hand, front_hand = "relaxed", "open"
    elif pose == "reach":
        if posture == "crouching":
            back_u, back_f = 12, -26
            front_u, front_f = -24, -18
        else:
            back_u, back_f = 18, -14
            front_u, front_f = -74, -10
        front_hand = "reach"
    elif pose == "riding":
        back_u, back_f = -44, -10
        front_u, front_f = -46, -8
        back_hand, front_hand = "grip", "grip"
    elif pose == "hand_on_shoulder":
        back_u, back_f = 18, -14
        front_u, front_f = -68, -14
        front_hand = "reach"
    elif pose == "holding_chai":
        back_u, back_f = (-4, -38) if posture == "sitting" else (18, -14)
        front_u, front_f = -30, -72
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "chai"
    elif pose == "holding_slip":
        back_u, back_f = 18, -14
        front_u, front_f = -48, -50
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "slip"
    elif pose == "holding_bag":
        back_u, back_f = 18, -14
        front_u, front_f = 6, -8
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "bag"
    elif pose == "holding_box":
        back_u, back_f = -28, -44
        front_u, front_f = -34, -56
        back_hand, front_hand = "grip", "grip"
        if auto_prop == "none":
            auto_prop = "box"
    elif pose == "ear":
        back_u, back_f = 14, -18
        front_u, front_f = -56, -144
        front_hand = "open"
    elif pose == "hands_up":
        back_u, back_f = -152, 12
        front_u, front_f = -144, -12
        back_hand, front_hand = "open", "open"
    elif pose == "covering_face":
        back_u, back_f = -142, -32
        front_u, front_f = -134, -40
        back_hand, front_hand = "open", "open"
    elif pose == "sip":
        back_u, back_f = (-4, -38) if posture == "sitting" else (18, -14)
        front_u, front_f = -60, -114
        front_hand = "grip"
        if auto_prop == "none":
            auto_prop = "chai"
    elif pose == "knees_clasp":
        back_u, back_f = 34, -30
        front_u, front_f = -30, -27
        back_hand, front_hand = "knees_clasp", "knees_clasp"
    else:  # idle
        if posture in ("walking", "running"):
            run_boost = 1.35 if posture == "running" else 1.0
            sway_a = math.sin(walk_phase) * 21.0 * run_boost
            back_u, back_f = 16 - sway_a, -26 - max(0.0, sway_a * 0.56)
            front_u, front_f = 12 + sway_a, -28 - max(0.0, -sway_a * 0.56)
            if posture == "running":
                back_hand, front_hand = "relaxed", "relaxed"
        elif posture == "sitting":
            sway_a = math.sin(t * 1.4) * 1.8
            back_u, back_f = -6 + sway_a, -38
            front_u, front_f = -2 - sway_a, -40
        elif posture == "stairs":
            sway_a = math.sin(t * 1.6) * 1.8
            back_u, back_f = -26 + sway_a, -22
            front_u, front_f = -22 - sway_a, -24
        elif posture == "floor":
            sway_a = math.sin(t * 1.3) * 1.6
            back_u, back_f = -8 + sway_a, -44
            front_u, front_f = -4 - sway_a, -46
        elif posture == "crouching":
            back_u, back_f = 6, -32
            front_u, front_f = -18, -24
            front_hand = "reach"
        else:
            # Arms-at-rest hang *back* (-X) and down, clear of the chest. Swinging them
            # forward (+X) put the sleeve across the torso, where the torso fill painted
            # over it: all that survived was a claw of fingertips at the chest, i.e. the
            # "hand coming out of the t-shirt" bug.
            sway_a = math.sin(t * 1.4) * 2.5
            back_u, back_f = -9 - sway_a, -12
            front_u, front_f = -13 + sway_a, -15

    if auto_prop != "none":
        front_hand = "grip"
    # A speaker uses a restrained alternating two-hand beat unless a story pose or prop owns the hands.
    if is_speaking and auto_prop == "none" and pose in ("idle", "talking"):
        beat = math.sin(t * 3.05 + 0.35)
        reach = 0.5 + 0.5 * math.sin(t * 1.52 + 0.7)
        amt = _clamp(0.22 + speech_amp * 0.78, 0.0, 1.0)
        back_u = 8.0 - beat * 7.0 * amt
        back_f = -32.0 - max(0.0, beat) * 13.0 * amt
        front_u = -18.0 + beat * 10.0 * amt + reach * 4.0
        front_f = -48.0 - max(0.0, -beat) * 17.0 * amt
        back_hand = front_hand = "gesture"
    return back_u, back_f, front_u, front_f, back_hand, front_hand, auto_prop


def draw_full_body_puppet_34(
    ctx, x, y, scale=1.0, t=0.0,
    facing="right",            # "right" | "left"
    posture="standing",        # "standing" | "sitting" | "walking" | "leaning" | "floor" | "crouching"
    pose="idle",               # "idle" | "talking" | "pointing" | "holding_phone" | "riding" | ...
    prop="none",               # "none" | "ladle" | "phone" | "diya" | "plate" | "lantern" | "chai" | "slip" | "bag" | "box"
    skin="#B88262",
    hair="#171415",
    hair_style="long_loose",
    outfit="#7B2D36",
    outfit_accent="#D4A44C",
    lower_outfit="#2B2C38",
    outfit_style="plain",
    face_shape="oval",
    body_build="average",
    beard_style="none",
    mustache_style="none",
    glasses_style="none",
    bindi_color=None,
    tilak=False,
    glasses=False,
    mustache=False,
    mouth_state="closed",
    emotion="neutral",
    red_eyes=False,
    sweat=False,
    tears=False,
    walk_phase=0.0,
    blink_offset=0.0,
    cast_shadow=True,
    shadow_offset_x=34,
    ink_outline=None,
    back_view=False,
    eyes_closed=False,
    tremble=0.0,
    prev_pose=None,
    pose_blend=1.0,
    mouth_open=None,
    speech_amp=None,
    viseme="auto",
    is_speaking=False,
    listener_react=0.0,
    vx=0.0,
    vy=0.0,
    ax=0.0,
    ay=0.0,
    move_sign=None,
    stop_settle=0.0,
    turn_scale=None,
    head_pitch=0.0,
    head_tilt=0.0,
):
    """
    v12 articulated 3/4 cutout puppet with ground-locked walk/run IK, anatomically shaped hands,
    velocity-driven body mechanics, six-viseme jaw/lip animation, and smooth pose/facing transitions.
    Anchor (x, y) is ground/floor level (stance shoe soles touch y=0 with no horizontal drift).
    """
    if glasses and glasses_style == "none":
        glasses_style = "round"
    if mustache and mustache_style == "none":
        mustache_style = "thin"

    is_female = hair_style in ("long_loose", "bun", "braid", "bob_cut", "hooded_saree")
    if outfit_style == "plain" and is_female:
        outfit_style = "saree"

    build_w = {"slim": 0.88, "average": 1.0, "broad": 1.13, "stout": 1.21}.get(body_build, 1.0)
    head_sx, head_sy = {
        "oval": (1.0, 1.0),
        "round": (1.07, 0.97),
        "square": (1.05, 0.99),
        "long": (0.93, 1.07),
        "sharp": (0.95, 1.03),
    }.get(face_shape, (1.0, 1.0))

    if cast_shadow:
        sh_h = 250 if posture in ("floor", "stairs") else (335 if posture in ("sitting", "crouching") else 435)
        draw_wall_shadow(
            ctx, x, y,
            height=sh_h * scale,
            width=112 * build_w * scale,
            offset_x=shadow_offset_x * scale,
            alpha=0.24,
        )

    if mouth_open is None:
        mouth_open = {"closed": 0.0, "mbp": 0.0, "half": 0.34, "ee": 0.28,
                      "eh": 0.48, "oh": 0.58, "aa": 0.92, "open": 0.82}.get(mouth_state, 0.0)
    if speech_amp is None:
        speech_amp = mouth_open if is_speaking else 0.0
    speech_amp = _clamp(speech_amp, 0.0, 1.0)
    mouth_open = _clamp(max(mouth_open, speech_amp * 0.92), 0.0, 1.0)
    if emotion in ("surprised", "shock"):
        mouth_open = max(mouth_open, 0.52)
    elif emotion == "laugh":
        mouth_open = max(mouth_open, 0.30 + 0.18 * abs(math.sin(t * 6.6)))
    elif emotion == "scared" and not is_speaking:
        mouth_open = max(mouth_open, 0.16)
    if viseme in ("closed", "mbp") and emotion not in ("surprised", "shock", "laugh"):
        mouth_open = min(mouth_open, 0.06 if viseme == "mbp" else 0.04)
    listener_react = _clamp(listener_react, 0.0, 1.0)

    breath = math.sin(t * 2.05 + blink_offset * 0.7) * (1.0 if posture in ("standing", "walking", "running", "leaning") else 0.65)
    blinking = eyes_closed or is_blinking(t, offset=blink_offset)
    if ink_outline is None:
        ink_outline = not STYLE_LINELESS
    ink_lw = 3.0 if ink_outline else 0.0
    talk_wave = math.sin(t * 4.2 + blink_offset) * 7.0 * speech_amp

    back_u, back_f, front_u, front_f, back_hand, front_hand, prop = _resolve_pose_rig(
        pose, posture, prop, talk_wave, walk_phase, t,
        is_speaking=is_speaking, speech_amp=speech_amp, listener_react=listener_react,
    )
    if prev_pose and prev_pose != pose and 0.0 <= pose_blend < 1.0:
        p_bu, p_bf, p_fu, p_ff, _, _, _ = _resolve_pose_rig(
            prev_pose, posture, prop, talk_wave, walk_phase, t
        )
        b = ease_in_out(pose_blend)
        back_u = lerp(p_bu, back_u, b)
        back_f = lerp(p_bf, back_f, b)
        front_u = lerp(p_fu, front_u, b)
        front_f = lerp(p_ff, front_f, b)

    if tremble:
        jit = math.sin(t * 47.0) * tremble
        back_u += jit
        front_u -= jit
        back_f += jit * 1.4
        front_f -= jit * 1.4

    long_sleeve = outfit_style in ("jacket", "collared_shirt", "kurta_placket", "salwar_dupatta")
    cuff_col = outfit_accent if outfit_style == "jacket" else None
    bare_feet = is_female and outfit_style == "salwar_dupatta"
    sandal_feet = is_female and outfit_style == "saree"

    face_sign = -1.0 if facing == "left" else 1.0
    if turn_scale is None:
        turn_scale = face_sign
    turn_scale = _clamp(turn_scale, -1.0, 1.0)
    if move_sign is None:
        local_v = float(vx) * face_sign
        move_sign = 1.0 if local_v >= 0.0 else -1.0
    move_sign = 1.0 if move_sign >= 0.0 else -1.0
    is_locomoting = posture in ("walking", "running")
    running = posture == "running"
    stride = 82.0 if running else 70.0
    body_v = float(vx) * face_sign
    body_lean = _clamp(body_v / 2200.0, -0.18, 0.18) if posture in ("standing", "walking", "running", "leaning") else 0.0
    settle = _clamp(stop_settle, -1.0, 1.0)
    head_pitch = float(head_pitch) + (7.0 if pose in ("holding_phone",) or prop == "phone" else 0.0)
    if emotion in ("sad",):
        head_pitch += 4.0
    elif emotion in ("confused",):
        head_tilt += 5.0 * math.sin(t * 0.75 + blink_offset)
    if emotion in ("laugh", "smile"):
        head_tilt += 1.7 * math.sin(t * 2.0 + blink_offset)
    head_nod = math.sin(t * 5.3 + blink_offset) * (1.25 * speech_amp) + math.sin(t * 2.15) * (1.5 * listener_react)
    head_pitch += head_nod
    neck_angle = math.radians(_clamp(head_tilt * 0.52 + head_pitch * 0.32, -18.0, 18.0))
    head_angle = math.radians(_clamp(head_tilt + head_pitch * 0.62, -24.0, 24.0))
    prop_swing = _clamp((ax * face_sign) / 2700.0 - (body_v / 3200.0) + settle * 0.12, -0.32, 0.32)
    wrist_back = _clamp(-ax * face_sign / 850.0 + math.sin(t * 2.8) * 2.0 * speech_amp, -9.0, 9.0)
    wrist_front = _clamp(-ax * face_sign / 740.0 + math.sin(t * 3.2 + 0.8) * 3.2 * speech_amp, -11.0, 11.0)

    if cast_shadow:
        # Tight ambient-occlusion contact under the soles complements (does not replace) the wall shadow.
        ctx.save()
        ctx.translate(x + shadow_offset_x * scale * 0.18, y + 4.0 * scale)
        ctx.scale(88.0 * scale, 11.5 * scale)
        ao = cairo.RadialGradient(0, 0, 0.0, 0, 0, 1.0)
        ao.add_color_stop_rgba(0.0, 0.015, 0.018, 0.026, 0.28)
        ao.add_color_stop_rgba(0.7, 0.015, 0.018, 0.026, 0.10)
        ao.add_color_stop_rgba(1.0, 0.015, 0.018, 0.026, 0.0)
        ctx.set_source(ao)
        ctx.arc(0, 0, 1, 0, math.tau)
        ctx.fill()
        ctx.restore()

    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale * turn_scale, scale)

    if posture == "floor":
        hip_y = -48.0
    elif posture == "stairs":
        hip_y = -62.0
    elif posture == "crouching":
        hip_y = -126.0
    elif posture == "sitting":
        hip_y = -142.0
    else:
        hip_y = -194.0
        if is_locomoting:
            bob = (1.0 - math.cos(2.0 * walk_phase)) * (3.2 if running else 1.35)
            hip_y -= bob
        else:
            # Standing contrapposto is a quiet hip/shoulder counter-sway, never a mechanical loop.
            hip_y -= 0.8 * math.sin(t * 0.72 + blink_offset)

    if posture in ("standing", "leaning"):
        back_base = _leg_sole_y(-8 * build_w, 14.0, 1.0, 1.6, 0.0,
                                bare=bare_feet, sandal=sandal_feet)
        front_base = _leg_sole_y(7 * build_w, 14.0, -1.0, 1.6, 0.0,
                                 bare=bare_feet, sandal=sandal_feet)
        hip_y = -max(back_base, front_base)

    posture_tilt = 0.22 if posture == "crouching" else (0.16 if posture == "stairs" else (0.09 if posture == "leaning" else (0.10 if pose == "riding" else 0.0)))
    torso_tilt = posture_tilt + body_lean + settle * 0.055
    shoulder_counter = -torso_tilt * 0.15 + math.sin(t * 1.15 + blink_offset) * (0.012 if posture in ("standing", "leaning") else 0.0)
    hip_sway = math.sin(t * 0.7 + blink_offset) * 1.25 if posture in ("standing", "leaning") and pose == "idle" else 0.0
    if tremble:
        ctx.translate(math.sin(t * 53.0) * tremble * 1.0, 0)

    # 1. Articulated Legs & Lower Garments
    if posture == "stairs":
        # Seated on an upper step (~40px above foot step) with bent knees & feet planted on step below
        _draw_two_segment_leg(
            ctx, -8, hip_y + 18, -116, 118, lower_outfit, skin, build_w=build_w,
            len_thigh=64, len_shin=64, foot_deg=0, bare_foot=bare_feet, sandal=sandal_feet,
            ink_lw=ink_lw, is_back=True,
        )
        _draw_two_segment_leg(
            ctx, 4, hip_y + 20, -114, 114, lower_outfit, skin, build_w=build_w,
            len_thigh=66, len_shin=64, foot_deg=0, bare_foot=bare_feet, sandal=sandal_feet,
            ink_lw=ink_lw, is_back=False,
        )
    elif posture == "sitting":
        if pose == "riding":
            # Motorcycle rider stance: thigh forward, shin angled back onto footpeg
            _draw_two_segment_leg(
                ctx, -6, hip_y + 18, -56, 76, lower_outfit, skin, build_w=build_w,
                len_thigh=74, len_shin=74, foot_deg=10, ink_lw=ink_lw, is_back=True,
            )
            _draw_two_segment_leg(
                ctx, 4, hip_y + 20, -58, 74, lower_outfit, skin, build_w=build_w,
                len_thigh=74, len_shin=74, foot_deg=8, ink_lw=ink_lw, is_back=False,
            )
        else:
            # Seated on chair/stool/bed/charpai/bench/stairs: 2 distinct bent legs, feet grounded at y=0
            _draw_two_segment_leg(
                ctx, -8, hip_y + 18, -76, 74, lower_outfit, skin, build_w=build_w,
                len_thigh=64, len_shin=102, foot_deg=0, bare_foot=bare_feet, sandal=sandal_feet,
                ink_lw=ink_lw, is_back=True,
            )
            _draw_two_segment_leg(
                ctx, 4, hip_y + 20, -78, 78, lower_outfit, skin, build_w=build_w,
                len_thigh=66, len_shin=102, foot_deg=0, bare_foot=bare_feet, sandal=sandal_feet,
                ink_lw=ink_lw, is_back=False,
            )
            if is_female and outfit_style == "saree":
                # Draped saree pleats over seated knees
                ctx.move_to(-26 * build_w, hip_y + 4)
                ctx.line_to(62, hip_y + 8)
                ctx.line_to(68, -14)
                ctx.line_to(22, -14)
                ctx.curve_to(16, hip_y + 44, -12, hip_y + 34, -26 * build_w, hip_y + 28)
                ctx.close_path()
                ctx.set_source_rgba(*hex_rgba(lower_outfit))
                ctx.fill_preserve()
                _stroke_if_ink(ctx, ink_outline, ink_lw)
    elif posture == "crouching":
        # Deep knee crouch reaching toward floor, both shoes flat on y=0
        _draw_two_segment_leg(
            ctx, -6, hip_y + 16, -34, 70, lower_outfit, skin, build_w=build_w,
            len_thigh=64, len_shin=68, foot_deg=8, bare_foot=bare_feet, sandal=sandal_feet,
            ink_lw=ink_lw, is_back=True,
        )
        _draw_two_segment_leg(
            ctx, 6, hip_y + 18, -62, 72, lower_outfit, skin, build_w=build_w,
            len_thigh=68, len_shin=76, foot_deg=0, bare_foot=bare_feet, sandal=sandal_feet,
            ink_lw=ink_lw, is_back=False,
        )
    elif posture == "floor":
        # Graceful side-3/4 seated-on-floor posture (folded knees, tucked ankles & clean side-profile foot)
        back_lcol = _shade_hex(lower_outfit, 0.84)
        # Back folded knee & shin tucked behind
        ctx.move_to(-18 * build_w, hip_y + 6)
        ctx.curve_to(-52, hip_y + 12, -56, -8, -24, -4)
        ctx.line_to(24, -4)
        ctx.curve_to(12, hip_y + 18, -4, hip_y + 14, -18 * build_w, hip_y + 6)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(back_lcol))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, ink_lw)

        # Tucked side-profile foot emerging naturally at front ankle
        _draw_footwear_34(
            ctx, 20, -1, -4, skin, bare=True if is_female else bare_feet,
            sandal=False, ink_lw=ink_lw, shade=0.96,
        )

        # Front folded thigh & knee resting comfortably on floor
        ctx.move_to(-26 * build_w, hip_y + 2)
        ctx.curve_to(12, hip_y - 2, 54, hip_y + 10, 62, -16)
        ctx.curve_to(64, -5, 42, -3, 12, -4)
        ctx.curve_to(-16, -4, -34 * build_w, -10, -26 * build_w, hip_y + 2)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(lower_outfit))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, ink_lw)

        # Subtle knee fold crease
        ctx.set_source_rgba(0, 0, 0, 0.16)
        ctx.set_line_width(2.0)
        ctx.move_to(8, hip_y + 18)
        ctx.curve_to(28, hip_y + 20, 42, -18, 22, -12)
        ctx.stroke()
    else:
        # Contact -> Down -> Passing -> Up gait; each foot has an independent support interval.
        if is_locomoting:
            s_w = math.sin(walk_phase)
            b_thigh = s_w * (25.0 if running else 20.0)
            f_thigh = -s_w * (25.0 if running else 20.0)
            b_knee = 8.0 + max(0.0, -math.cos(walk_phase)) * 28.0
            f_knee = 8.0 + max(0.0, math.cos(walk_phase)) * 28.0
            b_foot = max(-10.0, min(16.0, b_thigh * 0.32 + b_knee * 0.18))
            f_foot = max(-10.0, min(16.0, f_thigh * 0.32 + f_knee * 0.18))
        else:
            b_thigh, b_knee, b_foot = 1.0, 1.6, 0.0
            f_thigh, f_knee, f_foot = -1.0, 1.6, 0.0

        if is_female and outfit_style == "saree":
            # Feet stay planted through stance and lift cleanly through swing under the moving saree hem.
            if is_locomoting:
                bx, blift, bangle, _ = _walk_leg_target(walk_phase, stride, 0.5, move_sign, running)
                fx, flift, fangle, _ = _walk_leg_target(walk_phase, stride, 0.0, move_sign, running)
                _draw_footwear_34(ctx, bx, -blift - _sole_bottom_y(bangle, sandal=True), bangle,
                                  skin, sandal=True, ink_lw=ink_lw, shade=0.86)
                _draw_footwear_34(ctx, fx, -flift - _sole_bottom_y(fangle, sandal=True), fangle,
                                  skin, sandal=True, ink_lw=ink_lw, shade=1.0)
                f_thigh = -math.sin(walk_phase) * (25.0 if running else 20.0)
            else:
                _draw_footwear_34(ctx, -10, -_sole_bottom_y(b_foot, sandal=True), b_foot,
                                  skin, sandal=True, ink_lw=ink_lw, shade=0.86)
                _draw_footwear_34(ctx, 14, -_sole_bottom_y(f_foot, sandal=True), f_foot,
                                  skin, sandal=True, ink_lw=ink_lw, shade=1.0)
            # Flowing pleated saree drape
            sw = -f_thigh * 0.45
            ctx.move_to(-30 * build_w, hip_y + 4)
            ctx.line_to(28 * build_w, hip_y + 4)
            ctx.curve_to(34 * build_w, hip_y * 0.52, 36 * build_w + sw, -54, 38 * build_w + sw, -13)
            ctx.line_to(-34 * build_w - sw * 0.7, -13)
            ctx.curve_to(-33 * build_w, -54, -32 * build_w, hip_y * 0.52, -30 * build_w, hip_y + 4)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(lower_outfit))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
            if outfit_accent:
                ctx.set_source_rgba(*hex_rgba(outfit_accent))
                ctx.rectangle(-34 * build_w, -25, 70 * build_w, 10)
                ctx.fill()
            # Vertical pleat lines
            ctx.set_source_rgba(0, 0, 0, 0.18)
            ctx.set_line_width(1.8)
            for px_p in (-4, 4, 12):
                ctx.move_to(px_p, hip_y + 16)
                ctx.line_to(px_p + sw * 0.5, -14)
                ctx.stroke()
        else:
            # 2-segment articulated trousers / salwar legs; IK pins stance soles to the floor plane.
            if is_locomoting:
                bx, blift, bangle, bknee = _walk_leg_target(walk_phase, stride, 0.5, move_sign, running)
                fx, flift, fangle, fknee = _walk_leg_target(walk_phase, stride, 0.0, move_sign, running)
                _grounded_walk_leg(ctx, -8 * build_w, hip_y + 14, bx, blift, bangle, bknee,
                                   lower_outfit, skin, build_w, bare_feet, sandal_feet, ink_lw, True)
                _grounded_walk_leg(ctx, 7 * build_w, hip_y + 14, fx, flift, fangle, fknee,
                                   lower_outfit, skin, build_w, bare_feet, sandal_feet, ink_lw, False)
                f_thigh = -math.sin(walk_phase) * (25.0 if running else 20.0)
            else:
                _draw_two_segment_leg(
                    ctx, -8 * build_w, hip_y + 14, b_thigh, b_knee, lower_outfit, skin,
                    build_w=build_w, len_thigh=86, len_shin=86, foot_deg=b_foot,
                    bare_foot=bare_feet, sandal=sandal_feet, ink_lw=ink_lw, is_back=True,
                )
                _draw_two_segment_leg(
                    ctx, 7 * build_w, hip_y + 14, f_thigh, f_knee, lower_outfit, skin,
                    build_w=build_w, len_thigh=86, len_shin=86, foot_deg=f_foot,
                    bare_foot=bare_feet, sandal=sandal_feet, ink_lw=ink_lw, is_back=False,
                )
            # Flowing knee-length kurta kameez tunic skirt for salwar_dupatta
            if is_female and outfit_style == "salwar_dupatta":
                sw = -f_thigh * 0.35
                ctx.move_to(-29 * build_w, hip_y + 2)
                ctx.line_to(29 * build_w, hip_y + 2)
                ctx.line_to(34 * build_w + sw, -76)
                ctx.line_to(-32 * build_w - sw * 0.5, -76)
                ctx.close_path()
                ctx.set_source_rgba(*hex_rgba(outfit))
                ctx.fill_preserve()
                _stroke_if_ink(ctx, ink_outline, ink_lw)
                if outfit_accent:
                    ctx.set_source_rgba(*hex_rgba(outfit_accent, 0.85))
                    ctx.rectangle(-32 * build_w - sw * 0.5, -83, 66 * build_w + sw * 1.5, 6)
                    ctx.fill()

    # 2. Upper Body Pivot
    ctx.save()
    ctx.translate(hip_sway, hip_y + breath)
    ctx.rotate(torso_tilt)

    # Back arm (drawn behind torso); opposite shoulder lift counterbalances the torso lean.
    back_sh_y = -118.0 - shoulder_counter * 20.0
    front_sh_y = -118.0 + shoulder_counter * 20.0
    _draw_two_segment_arm(
        ctx, 17 * build_w, back_sh_y, back_u, back_f, skin, outfit,
        ink_lw=ink_lw, prop="none", t=t, long_sleeve=long_sleeve,
        cuff_color=cuff_col, hand_mode=back_hand, is_back=True,
        wrist_deg=wrist_back, prop_swing=prop_swing,
    )

    # Back hair drape (long_loose or braid)
    if hair_style == "long_loose":
        sway_h = math.sin(t * 1.6) * 3.0
        ctx.move_to(-12, -218)
        ctx.curve_to(-54, -184, -60 + sway_h, -96, -40 + sway_h, -24)
        ctx.curve_to(-20 + sway_h * 0.5, -44, -14, -120, 4, -184)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(hair))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, ink_lw)
    elif hair_style == "braid":
        for bi in range(6):
            by = -182 + bi * 22
            bx = -34 - (bi % 2) * 5
            ctx.arc(bx, by, 13 - bi * 0.8, 0, math.tau)
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, 2.4)
        if outfit_accent:
            ctx.set_source_rgba(*hex_rgba(outfit_accent))
            ctx.arc(-36, -54, 6, 0, math.tau)
            ctx.fill()

    # Curved neck follows the head pivot; collar later covers the lower attachment cleanly.
    ctx.save()
    ctx.translate(0, -172)
    ctx.rotate(neck_angle)
    ctx.move_to(-9, 0)
    ctx.curve_to(-10, 12, -13, 26, -11, 42)
    ctx.curve_to(-5, 47, 7, 47, 13, 42)
    ctx.curve_to(10, 27, 10, 12, 12, 0)
    ctx.curve_to(6, 5, -3, 5, -9, 0)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(skin))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 2.5)
    # Soft sub-mental and side neck shadows give a round anatomical transition.
    ctx.set_source_rgba(0, 0, 0, 0.18)
    ctx.move_to(-8, 2)
    ctx.curve_to(-1, 14, 8, 15, 12, 2)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.10)
    ctx.move_to(8, 11)
    ctx.curve_to(6, 22, 7, 32, 10, 40)
    ctx.line_to(5, 42)
    ctx.curve_to(3, 31, 4, 19, 4, 12)
    ctx.close_path()
    ctx.fill()
    ctx.restore()

    # Torso (sculpted 3/4 chest, shoulders & waist)
    tw = 31 * build_w
    ctx.move_to(-tw, -128)
    ctx.curve_to(-tw * 0.78, -141, tw * 0.52, -141, tw * 0.94, -126)
    ctx.curve_to(tw * 1.06, -92, tw * 0.92, -40, tw * 0.96, 10)
    ctx.line_to(-tw * 0.96, 10)
    ctx.curve_to(-tw * 0.92, -40, -tw * 1.08, -92, -tw, -128)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(outfit))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, ink_lw)

    # Subtle 2.5D side torso shading
    ctx.set_source_rgba(0, 0, 0, 0.13)
    ctx.move_to(-tw, -126)
    ctx.curve_to(-tw * 0.48, -126, -tw * 0.36, -55, -tw * 0.48, 8)
    ctx.line_to(-tw * 0.95, 8)
    ctx.close_path()
    ctx.fill()

    # Outfit collars, plackets, jackets, and saree/dupatta drapes
    if outfit_style == "collared_shirt":
        ctx.set_source_rgba(*hex_rgba(outfit_accent or "#E8E8E8", 0.94))
        ctx.move_to(-14, -139)
        ctx.line_to(3, -116)
        ctx.line_to(19, -138)
        ctx.line_to(12, -141)
        ctx.line_to(3, -127)
        ctx.line_to(-9, -141)
        ctx.close_path()
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, 1.8)
        ctx.set_source_rgba(0, 0, 0, 0.28)
        ctx.set_line_width(2.2)
        ctx.move_to(4, -116)
        ctx.line_to(6, 6)
        ctx.stroke()
    elif outfit_style == "kurta_placket":
        ctx.set_source_rgba(*hex_rgba(outfit_accent or "#D4A44C", 0.88))
        ctx.rectangle(-1, -136, 12, 58)
        ctx.fill()
    elif outfit_style == "jacket":
        # Inner shirt V + jacket collar & accent zipper panel
        ctx.set_source_rgba(*hex_rgba("#2A3038"))
        ctx.move_to(-8, -138)
        ctx.line_to(4, -116)
        ctx.line_to(14, -138)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgba(*hex_rgba(outfit_accent or "#1C212B", 0.92))
        ctx.move_to(-4, -134)
        ctx.line_to(15, -134)
        ctx.line_to(13, 8)
        ctx.line_to(-3, 8)
        ctx.close_path()
        ctx.fill()
        # Zipper seam
        ctx.set_source_rgba(0, 0, 0, 0.35)
        ctx.set_line_width(1.8)
        ctx.move_to(5.5, -134)
        ctx.line_to(5.5, 8)
        ctx.stroke()
    elif outfit_accent and is_female:
        ctx.move_to(-tw * 0.86, -132)
        ctx.line_to(-4, -136)
        ctx.line_to(tw * 0.95, -20)
        ctx.line_to(tw * 0.42, -8)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(outfit_accent, 0.88))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, 2.0)

    # 3. 3/4 head articulated around the neck base, so nods do not look like a floating head.
    ctx.save()
    ctx.translate(0, -172)
    ctx.rotate(neck_angle)
    ctx.translate(4, -34)
    ctx.rotate(head_angle)
    ctx.scale(head_sx, head_sy)

    if hair_style == "hooded_saree":
        ctx.move_to(-44, 58)
        ctx.curve_to(-56, -45, -24, -64, 18, -56)
        ctx.curve_to(44, -48, 38, 18, 22, 56)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(outfit))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, ink_lw)

    # Anatomical ear drawn at back-temple BEFORE head silhouette so inner attachment is seamless
    ctx.save()
    ctx.arc(-37, 2, 9.5, math.pi * 0.42, math.pi * 1.62)
    ctx.set_source_rgba(*hex_rgba(_shade_hex(skin, 0.94)))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, 2.4)
    ctx.restore()

    # Sculpted 3/4 head silhouette
    jaw_y = 45 if face_shape != "square" else 42
    jaw_drop = 8.5 * mouth_open
    chin_x = 9 if face_shape == "sharp" else 5

    def _head_path():
        ctx.move_to(-4, -50)
        ctx.curve_to(31, -50, 43, -21, 41, 4)
        ctx.curve_to(39, 27, 26, jaw_y + jaw_drop, chin_x, jaw_y + jaw_drop)
        ctx.curve_to(-20, jaw_y + jaw_drop, -37, 24, -39, -5)
        ctx.curve_to(-41, -33, -27, -50, -4, -50)
        ctx.close_path()

    _head_path()
    ctx.set_source_rgba(*hex_rgba(skin))
    ctx.fill_preserve()
    _stroke_if_ink(ctx, ink_outline, ink_lw)

    # Inner ear concha detail
    ctx.set_source_rgba(0, 0, 0, 0.22)
    ctx.set_line_width(1.6)
    ctx.arc(-36, 2, 4.5, math.pi * 0.6, math.pi * 1.45)
    ctx.stroke()

    if back_view:
        ctx.move_to(-42, 8)
        ctx.curve_to(-50, -48, -18, -64, 14, -56)
        ctx.curve_to(42, -48, 48, -10, 42, 12)
        if hair_style in ("long_loose", "braid"):
            ctx.curve_to(46, 62, 30, 112, 6, 128)
            ctx.curve_to(-20, 114, -42, 64, -42, 8)
        else:
            ctx.curve_to(30, 42, -20, 46, -42, 8)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba(outfit if hair_style == "hooded_saree" else hair))
        ctx.fill_preserve()
        _stroke_if_ink(ctx, ink_outline, ink_lw)
        if hair_style == "bun":
            ctx.arc(-6, -22, 20, 0, math.tau)
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
        if hair_style == "braid":
            for bi in range(5):
                ctx.arc(-2, 46 + bi * 22, 13 - bi * 0.8, 0, math.tau)
                ctx.set_source_rgba(*hex_rgba(hair))
                ctx.fill_preserve()
                _stroke_if_ink(ctx, ink_outline, 2.4)
    else:
        # Beards clipped cleanly to the lower jaw contour (never floating inside chin)
        if beard_style != "none":
            ctx.save()
            if beard_style != "elder_beard":
                _head_path()
                ctx.clip()
            if beard_style == "stubble":
                ctx.set_source_rgba(*hex_rgba(hair, 0.22))
                ctx.move_to(-28, 12)
                ctx.curve_to(-6, 20, 22, 20, 42, 12)
                ctx.line_to(42, jaw_y + 6 + jaw_drop)
                ctx.line_to(-28, jaw_y + 6 + jaw_drop)
                ctx.close_path()
                ctx.fill()
            elif beard_style == "full_beard":
                ctx.set_source_rgba(*hex_rgba(hair, 0.94))
                ctx.move_to(-28, 10)
                ctx.curve_to(-8, 22, 20, 22, 42, 14)
                ctx.line_to(42, jaw_y + 8 + jaw_drop)
                ctx.line_to(-28, jaw_y + 8 + jaw_drop)
                ctx.close_path()
                ctx.fill()
            elif beard_style == "goatee":
                ctx.set_source_rgba(*hex_rgba(hair, 0.92))
                ctx.move_to(5, 28)
                ctx.curve_to(14, 24, 26, 24, 34, 28)
                ctx.line_to(34, jaw_y + 6 + jaw_drop)
                ctx.line_to(5, jaw_y + 6 + jaw_drop)
                ctx.close_path()
                ctx.fill()
            elif beard_style == "elder_beard":
                ctx.set_source_rgba(*hex_rgba(hair, 0.95))
                ctx.move_to(-22, 10)
                ctx.curve_to(-16, 56, 28, 60, 39, 18)
                ctx.curve_to(24, 24, 2, 24, -22, 10)
                ctx.close_path()
                ctx.fill_preserve()
                _stroke_if_ink(ctx, ink_outline, 2.0)
            ctx.restore()

        # Hairstyles & Headwear
        if hair_style == "bun":
            ctx.arc(-44, -14, 17, 0, math.tau)
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
        if hair_style == "turban":
            tcol = outfit_accent or "#8C3B2B"
            ctx.move_to(-45, -10)
            ctx.curve_to(-52, -56, -12, -74, 24, -62)
            ctx.curve_to(48, -52, 48, -20, 36, -12)
            ctx.curve_to(14, -26, -16, -24, -45, -10)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(tcol))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
            # Layered Sikh dastar folds
            ctx.set_source_rgba(0, 0, 0, 0.24)
            ctx.set_line_width(2.2)
            for fy in (-38, -27):
                ctx.move_to(-34, fy + 4)
                ctx.curve_to(-4, fy - 12, 20, fy - 8, 37, fy + 8)
                ctx.stroke()
        elif hair_style == "cap_worker":
            ctx.move_to(-42, -16)
            ctx.curve_to(-42, -54, 18, -62, 38, -24)
            ctx.line_to(56, -16)
            ctx.line_to(-42, -14)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(outfit_accent or "#2E4057"))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
        elif hair_style == "balding_elder":
            ctx.move_to(-41, 4)
            ctx.curve_to(-46, -24, -30, -36, -14, -24)
            ctx.curve_to(-22, -12, -28, 2, -41, 4)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
        elif hair_style == "curly_male":
            ctx.move_to(-40, -4)
            ctx.curve_to(-46, -46, -16, -60, 16, -54)
            ctx.curve_to(38, -48, 44, -28, 36, -16)
            ctx.curve_to(22, -30, 0, -32, -20, -22)
            ctx.curve_to(-28, -16, -32, -6, -40, -4)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
            for cx_c, cy_c, cr in [(-28, -32, 11), (-12, -46, 12), (8, -48, 12), (25, -40, 10)]:
                ctx.arc(cx_c, cy_c, cr, 0, math.tau)
                ctx.set_source_rgba(*hex_rgba(hair))
                ctx.fill()
        elif hair_style == "bob_cut":
            ctx.move_to(-44, 24)
            ctx.curve_to(-50, -44, -18, -62, 16, -54)
            ctx.curve_to(40, -48, 44, -24, 36, -14)
            ctx.curve_to(18, -30, -6, -32, -22, -14)
            ctx.curve_to(-28, 2, -28, 18, -44, 24)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
        elif hair_style == "hooded_saree":
            # Parted hair peeking beneath saree pallu hood + draped pallu border across crown
            ctx.move_to(-36, -14)
            ctx.curve_to(-32, -46, -4, -54, 22, -46)
            ctx.curve_to(34, -40, 38, -28, 36, -20)
            ctx.curve_to(22, -32, 2, -34, -18, -24)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, 2.2)
            # Pallu hood rim & gold trim
            ctx.move_to(-40, 6)
            ctx.curve_to(-42, -44, -12, -58, 20, -50)
            ctx.curve_to(34, -46, 40, -34, 38, -24)
            ctx.curve_to(24, -40, -6, -44, -28, -22)
            ctx.curve_to(-34, -12, -36, -2, -40, 6)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(outfit))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, 2.2)
        else:
            ctx.move_to(-40, -4)
            ctx.curve_to(-46, -46, -16, -59, 15, -53)
            ctx.curve_to(38, -48, 44, -28, 37, -16)
            ctx.curve_to(23, -30, 2, -33, -18, -23)
            ctx.curve_to(-27, -17, -31, -6, -40, -4)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.fill_preserve()
            _stroke_if_ink(ctx, ink_outline, ink_lw)
            if hair_style == "parted_male":
                ctx.set_source_rgba(*hex_rgba(skin, 0.65))
                ctx.set_line_width(2.2)
                ctx.move_to(-5, -46)
                ctx.line_to(8, -29)
                ctx.stroke()
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.12)
                ctx.set_line_width(2.6)
                ctx.move_to(-16, -43)
                ctx.curve_to(0, -49, 16, -45, 26, -34)
                ctx.stroke()

        if bindi_color:
            ctx.set_source_rgba(*hex_rgba(bindi_color))
            ctx.arc(19, -20, 3.3, 0, math.tau)
            ctx.fill()
        if tilak:
            ctx.set_source_rgba(0.92, 0.92, 0.92, 0.92)
            ctx.set_line_width(2.0)
            for ty in (-25, -21, -17):
                ctx.move_to(10, ty)
                ctx.line_to(29, ty)
                ctx.stroke()

        # Expressive clipped eyes, small eye saccades, and emotion-specific lids/brows.
        saccade_x = math.sin(t * 1.17 + blink_offset * 1.8) * 1.15 + math.sin(t * 2.67) * 0.45
        saccade_y = math.sin(t * 0.73 + blink_offset) * 0.55 + (1.25 if pose == "holding_phone" or prop == "phone" else 0.0)
        for eye_i, (ex, erx) in enumerate([(4, 8.8), (29, 6.8)]):
            ey = -6
            if emotion in ("scared", "surprised", "shock"):
                ey_scale = 1.02
            elif emotion in ("sad", "tired"):
                ey_scale = 0.52
            elif emotion in ("smile", "laugh"):
                ey_scale = 0.64
            elif emotion in ("human_villain", "sinister", "angry"):
                ey_scale = 0.68
            else:
                ey_scale = 0.78
            pupil_x = ex + 2.2 + saccade_x
            pupil_y = ey + saccade_y
            if emotion in ("sad", "confused") and eye_i == 0:
                pupil_y += 0.65
            if blinking and not red_eyes:
                ctx.set_source_rgba(0.10, 0.07, 0.06, 0.92)
                ctx.set_line_width(2.5)
                ctx.move_to(ex - erx, ey + 1)
                ctx.curve_to(ex - erx * 0.3, ey + 3.5, ex + erx * 0.3, ey + 3.5, ex + erx, ey + 1)
                ctx.stroke()
            else:
                # Sclera clipped so iris never bleeds outside eye contour
                ctx.save()
                ctx.translate(ex, ey)
                ctx.scale(1.0, ey_scale)
                ctx.arc(0, 0, erx, 0, math.tau)
                ctx.restore()
                if red_eyes or emotion == "possessed":
                    ctx.set_source_rgba(0.08, 0.04, 0.05, 1.0)
                else:
                    ctx.set_source_rgba(0.97, 0.96, 0.94, 1.0)
                ctx.fill_preserve()

                ctx.save()
                ctx.clip()
                if red_eyes or emotion == "possessed":
                    ctx.set_source_rgba(1.0, 0.16, 0.16, 0.95)
                    ctx.arc(pupil_x, pupil_y, 4.0, 0, math.tau)
                    ctx.fill()
                else:
                    pr = 3.0 if emotion in ("scared", "surprised", "shock") else 4.1
                    ctx.set_source_rgba(0.14, 0.09, 0.07, 1.0)
                    ctx.arc(pupil_x, pupil_y, pr, 0, math.tau)
                    ctx.fill()
                    ctx.set_source_rgba(0.05, 0.03, 0.03, 1.0)
                    ctx.arc(pupil_x + 0.2, pupil_y, pr * 0.56, 0, math.tau)
                    ctx.fill()
                    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.92)
                    ctx.arc(pupil_x - 1.1, pupil_y - 1.4, 1.3, 0, math.tau)
                    ctx.fill()
                ctx.restore()

                # Upper eyelid crease & lash line
                ctx.save()
                ctx.translate(ex, ey)
                ctx.scale(1.0, ey_scale)
                ctx.arc(0, 0, erx, 0, math.tau)
                ctx.restore()
                _stroke_if_ink(ctx, ink_outline, 1.9)

            # Curved Eyebrows
            ctx.set_source_rgba(*hex_rgba(hair if hair_style != "balding_elder" else "#4A494E"))
            ctx.set_line_width(2.8)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            if emotion in ("angry", "sinister", "human_villain"):
                ctx.move_to(ex - erx, ey - 8.5)
                ctx.curve_to(ex - erx * 0.1, ey - 10.0, ex + erx * 0.45, ey - 14.2, ex + erx, ey - 16.0)
            elif emotion == "confused":
                lift = 5.2 if eye_i == 0 else -0.8
                ctx.move_to(ex - erx, ey - 11.0 - lift * 0.15)
                ctx.curve_to(ex - erx * 0.15, ey - 14.2 - lift, ex + erx * 0.48, ey - 14.0 - lift, ex + erx, ey - 11.5 - lift * 0.2)
            elif emotion in ("scared", "surprised", "shock"):
                ctx.move_to(ex - erx, ey - 11.5)
                ctx.curve_to(ex - erx * 0.15, ey - 19.0, ex + erx * 0.48, ey - 19.0, ex + erx, ey - 12.5)
            elif emotion in ("sad", "tired"):
                lift = 3.5 if eye_i == 0 else 0.8
                ctx.move_to(ex - erx, ey - 10.0)
                ctx.curve_to(ex - erx * 0.18, ey - 15.5 - lift, ex + erx * 0.45, ey - 14.4, ex + erx, ey - 12.8)
            else:
                ctx.move_to(ex - erx, ey - 12.0)
                ctx.curve_to(ex, ey - 14.5, ex + erx * 0.5, ey - 14.0, ex + erx, ey - 11.5)
            ctx.stroke()

        # Glasses
        if glasses_style == "round":
            ctx.set_source_rgba(0.12, 0.12, 0.13, 0.94)
            ctx.set_line_width(2.2)
            ctx.new_sub_path(); ctx.arc(4, -6, 11.2, 0, math.tau)
            ctx.new_sub_path(); ctx.arc(29, -6, 9.2, 0, math.tau)
            ctx.move_to(15.2, -6); ctx.line_to(19.8, -6)
            ctx.move_to(-7.2, -6); ctx.line_to(-34, -4)
            ctx.stroke()
        elif glasses_style == "square":
            ctx.set_source_rgba(0.10, 0.10, 0.12, 0.94)
            ctx.set_line_width(2.4)
            ctx.rectangle(-8, -15, 23, 18)
            ctx.rectangle(20, -15, 19, 18)
            ctx.move_to(15, -7); ctx.line_to(20, -7)
            ctx.stroke()
        elif glasses_style == "half_rim":
            ctx.set_source_rgba(0.14, 0.12, 0.10, 0.94)
            ctx.set_line_width(2.6)
            ctx.move_to(-7, -13.5); ctx.line_to(15, -13.5)
            ctx.move_to(20, -13.5); ctx.line_to(38, -13.5)
            ctx.move_to(15, -13.5); ctx.line_to(20, -13.5)
            ctx.stroke()

        # Sculpted 3/4 Nose
        ctx.set_source_rgba(0.14, 0.09, 0.07, 0.68)
        ctx.set_line_width(2.2)
        ctx.move_to(21, -4)
        ctx.curve_to(24, 3, 27, 7, 27.5, 10)
        ctx.curve_to(25, 12.5, 21, 12.5, 18, 11.5)
        ctx.stroke()

        # Mustache
        if mustache_style == "thin":
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.move_to(6, 19)
            ctx.curve_to(16, 14.5, 27, 15.5, 33, 20)
            ctx.line_to(6, 21.5)
            ctx.close_path()
            ctx.fill()
        elif mustache_style == "thick":
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.move_to(3, 18)
            ctx.curve_to(16, 11.5, 29, 13.5, 35, 20.5)
            ctx.line_to(3, 23.5)
            ctx.close_path()
            ctx.fill()
        elif mustache_style == "handlebar":
            ctx.set_source_rgba(*hex_rgba(hair))
            ctx.set_line_width(3.8)
            ctx.move_to(1, 17)
            ctx.curve_to(10, 22.5, 27, 21.5, 37, 15.5)
            ctx.stroke()

        # Six-viseme mouth: lip seal, /m-b-p/, /ee/, /eh/, /aa/, /oh/ plus a moving mandible.
        my = 24.5
        if viseme == "auto":
            viseme = mouth_state if mouth_state in ("closed", "mbp", "ee", "eh", "aa", "oh") else (
                "closed" if mouth_open < 0.08 else ("aa" if mouth_open > 0.62 else "eh"))
        if viseme not in ("closed", "mbp", "ee", "eh", "aa", "oh"):
            viseme = "closed" if mouth_open < 0.08 else "aa"
        if viseme in ("closed", "mbp") and emotion in ("surprised", "shock", "scared") and mouth_open > 0.1:
            viseme = "oh"
        elif viseme in ("closed", "mbp") and emotion == "laugh" and mouth_open > 0.18:
            viseme = "aa"
        jaw_drop = 8.5 * mouth_open
        mouth_y = my + jaw_drop * 0.22
        if viseme in ("closed", "mbp") or mouth_open < 0.075:
            # Lip closure is a small, shaped line; /m-b-p/ compresses rather than opening the jaw.
            lip_w = 2.9 if viseme == "mbp" else 2.25
            ctx.set_source_rgba(0.18, 0.07, 0.075, 0.94)
            ctx.set_line_width(lip_w)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            if emotion in ("smile", "laugh"):
                ctx.move_to(8, mouth_y + 0.3)
                ctx.curve_to(14, mouth_y + 5.5, 23, mouth_y + 5.5, 30, mouth_y - 0.2)
            elif emotion in ("scared", "sad"):
                ctx.move_to(10, mouth_y + 2.3)
                ctx.curve_to(16, mouth_y - 1.3, 22, mouth_y - 1.3, 27, mouth_y + 2.3)
            elif emotion in ("angry", "human_villain"):
                ctx.move_to(8, mouth_y + 1.6)
                ctx.curve_to(17, mouth_y + 1.4, 24, mouth_y - 1.0, 31, mouth_y - 2.4)
            else:
                ctx.move_to(9.5, mouth_y + 0.6)
                ctx.curve_to(15, mouth_y + 1.4, 22, mouth_y + 1.3, 28, mouth_y + 0.4)
            ctx.stroke()
        else:
            if viseme == "ee":
                rx, ry = 10.0 + 1.4 * mouth_open, 1.6 + 1.8 * mouth_open
                cy = mouth_y + 1.0
            elif viseme == "eh":
                rx, ry = 7.2 + 1.4 * mouth_open, 2.4 + 4.8 * mouth_open
                cy = mouth_y + 1.3
            elif viseme == "oh":
                rx, ry = 4.8 + 1.5 * mouth_open, 3.2 + 5.8 * mouth_open
                cy = mouth_y + 1.9
            else:  # aa
                rx, ry = 6.2 + 2.1 * mouth_open, 3.0 + 6.5 * mouth_open
                cy = mouth_y + 2.0
            # Jaw movement is visible as the lower lip/chin follows the opening, not as a static black oval.
            ctx.save()
            ctx.translate(19.0, cy)
            ctx.scale(rx, ry)
            ctx.arc(0, 0, 1.0, 0, math.tau)
            ctx.restore()
            ctx.set_source_rgba(0.15, 0.045, 0.055, 0.98)
            ctx.fill_preserve()
            ctx.save()
            ctx.clip()
            if viseme in ("ee", "eh", "aa") and mouth_open > 0.22:
                ctx.set_source_rgba(0.96, 0.94, 0.88, 0.96)
                ctx.move_to(10.0, cy - ry * 0.78)
                ctx.curve_to(14.0, cy - ry * 1.02, 24.0, cy - ry * 1.02, 28.0, cy - ry * 0.72)
                ctx.line_to(28.0, cy - ry * 0.22)
                ctx.curve_to(22.0, cy + 0.15, 16.0, cy + 0.15, 10.0, cy - ry * 0.22)
                ctx.close_path()
                ctx.fill()
            if mouth_open > 0.42:
                ctx.set_source_rgba(0.60, 0.22, 0.27, 0.9)
                ctx.save()
                ctx.translate(19.0, cy + ry * 0.54)
                ctx.scale(rx * 0.55, max(1.2, ry * 0.36))
                ctx.arc(0, 0, 1.0, 0, math.tau)
                ctx.restore()
                ctx.fill()
            ctx.restore()
            ctx.save()
            ctx.translate(19.0, cy)
            ctx.scale(rx, ry)
            ctx.arc(0, 0, 1.0, 0, math.tau)
            ctx.restore()
            _stroke_if_ink(ctx, ink_outline, 1.7)
            # Soft chin/mandible crease tracks the jaw without cutting through the lips.
            ctx.set_source_rgba(0.18, 0.09, 0.08, 0.24)
            ctx.set_line_width(1.2)
            ctx.move_to(12, my + 7.0 + jaw_drop * 0.32)
            ctx.curve_to(17, my + 10.0 + jaw_drop * 0.42, 23, my + 10.0 + jaw_drop * 0.42, 28, my + 6.5 + jaw_drop * 0.3)
            ctx.stroke()

        if sweat:
            dy = -24 + ((t * 18) % 20)
            ctx.set_source_rgba(0.78, 0.92, 1.0, 0.86)
            ctx.move_to(-13, dy - 5)
            ctx.curve_to(-16, dy, -16, dy + 3.5, -13, dy + 3.5)
            ctx.curve_to(-10, dy + 3.5, -10, dy, -13, dy - 5)
            ctx.fill()
        if tears:
            ty = 3 + ((t * 22) % 26)
            ctx.set_source_rgba(0.75, 0.90, 1.0, 0.85)
            ctx.arc(4, ty, 2.6, 0, math.tau)
            ctx.fill()

    ctx.restore()  # end head

    # 4. Front Arm (drawn over torso, holds props with wrapped 5-finger grip).
    # The sleeve is wider than the arm bone, so the fill goes down first: where the
    # arm crosses the body the cuff band must occlude the torso, never the reverse.
    _draw_two_segment_arm(
        ctx, -11 * build_w, front_sh_y, front_u, front_f, skin, outfit,
        ink_lw=ink_lw, prop=prop, t=t, long_sleeve=long_sleeve,
        cuff_color=cuff_col, hand_mode=front_hand, is_back=False,
        wrist_deg=wrist_front, prop_swing=prop_swing,
    )

    ctx.restore()  # end upper body
    ctx.restore()  # end puppet


def generate_unique_cast(story_seed=None, roles=None):
    """
    Generate 100% unique Character DNA dicts for draw_full_body_puppet_34() so every story
    and every subscriber gets distinct faces, builds, hairstyles, beards, glasses, and outfits.
    roles: list of dicts like [{"name": "rakesh", "gender": "male", "age": "adult"}, ...]
    """
    import hashlib
    import random
    import time

    seed_str = str(story_seed) if story_seed else f"{time.time_ns()}-{os.getpid()}"
    seed_int = int(hashlib.sha256(seed_str.encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(seed_int)

    skins = ["#D6A583", "#C6906B", "#B88262", "#A46E4E", "#8D5A3B", "#784A30"]
    male_hairs = ["short_male", "parted_male", "curly_male", "cap_worker", "turban"]
    elder_male_hairs = ["balding_elder", "parted_male", "turban"]
    female_hairs = ["long_loose", "bun", "braid", "bob_cut", "hooded_saree"]
    face_shapes = ["oval", "round", "square", "long", "sharp"]
    builds = ["slim", "average", "broad", "stout"]
    male_outfits = [
        ("#2A4668", "#D8C29D", "#1E242E", "collared_shirt"),
        ("#4A5D3F", "#C4B48C", "#23262B", "jacket"),
        ("#7A4A2E", "#E2C17A", "#2B2420", "kurta_placket"),
        ("#3B334D", "#C8A96A", "#1C1B24", "collared_shirt"),
        ("#6B2D35", "#D4A44C", "#242228", "kurta_placket"),
        ("#2E5259", "#B8D0D4", "#1B2328", "jacket"),
    ]
    female_outfits = [
        ("#7B2D36", "#D4A44C", "#5E1E26", "saree"),
        ("#1E5245", "#E0B65C", "#163D33", "saree"),
        ("#4E2A63", "#D8A657", "#361D45", "salwar_dupatta"),
        ("#9C4528", "#E6C47A", "#6E2E1A", "saree"),
        ("#284B63", "#D9B36C", "#1C3547", "salwar_dupatta"),
        ("#8B3A52", "#E2C08D", "#5E2436", "saree"),
    ]

    if not roles:
        roles = [
            {"name": "lead", "gender": "male", "age": "adult"},
            {"name": "elder", "gender": "male", "age": "elder"},
            {"name": "companion", "gender": "female", "age": "adult"},
        ]

    rng.shuffle(skins)
    rng.shuffle(face_shapes)
    rng.shuffle(builds)
    rng.shuffle(male_outfits)
    rng.shuffle(female_outfits)

    cast = {}
    for idx, r in enumerate(roles):
        name = r.get("name", f"char_{idx + 1}")
        gender = r.get("gender", "male")
        age = r.get("age", "adult")
        skin = skins[idx % len(skins)]
        face_shape = face_shapes[idx % len(face_shapes)]
        body_build = builds[idx % len(builds)]
        hair_color = "#6E6D72" if age == "elder" else rng.choice(["#141214", "#1E1816", "#261E1A"])

        if gender == "female":
            hs = "hooded_saree" if age == "elder" else female_hairs[idx % len(female_hairs)]
            o_main, o_acc, o_low, o_style = female_outfits[idx % len(female_outfits)]
            cast[name] = {
                "skin": skin,
                "hair": hair_color,
                "hair_style": hs,
                "outfit": o_main,
                "outfit_accent": o_acc,
                "lower_outfit": o_low,
                "outfit_style": o_style,
                "face_shape": face_shape,
                "body_build": body_build,
                "beard_style": "none",
                "mustache_style": "none",
                "glasses_style": rng.choice(["none", "round"]) if age == "elder" else "none",
                "bindi_color": rng.choice(["#C1121F", "#8B1E24", None]),
                "blink_offset": round(idx * 0.65, 2),
            }
        else:
            hs = elder_male_hairs[idx % len(elder_male_hairs)] if age == "elder" else male_hairs[idx % len(male_hairs)]
            o_main, o_acc, o_low, o_style = male_outfits[idx % len(male_outfits)]
            cast[name] = {
                "skin": skin,
                "hair": hair_color,
                "hair_style": hs,
                "outfit": o_main,
                "outfit_accent": o_acc,
                "lower_outfit": o_low,
                "outfit_style": o_style,
                "face_shape": face_shape,
                "body_build": body_build,
                "beard_style": rng.choice(["elder_beard", "none", "stubble"]) if age == "elder" else rng.choice(["none", "stubble", "full_beard", "goatee"]),
                "mustache_style": rng.choice(["thick", "handlebar", "thin"]) if age == "elder" else rng.choice(["none", "thin", "thick"]),
                "glasses_style": rng.choice(["round", "square", "half_rim"]) if age == "elder" else rng.choice(["none", "none", "square", "round"]),
                "bindi_color": None,
                "blink_offset": round(idx * 0.65, 2),
            }
    return cast
