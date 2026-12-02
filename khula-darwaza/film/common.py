"""Shared drawing helpers for the KHULA DARWAZA film (Style A: cutout-ink puppets + Indian rooms)."""
import math
import os
import sys

SKILL_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                             "manish-the-tech-horror-studio", "scripts")
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

import numpy as np  # noqa: E402
import horror_engine as he  # noqa: E402
from horror_engine import cairo, hex_rgba  # noqa: E402

try:
    from PIL import Image as _PILImage, ImageDraw as _PILDraw, ImageFont as _PILFont
except Exception:  # pragma: no cover
    _PILImage = _PILDraw = _PILFont = None

TAU = math.tau
INK = (0.07, 0.06, 0.06)
FONT = "Noto Sans"

_FONT_FILE_CACHE = {}
_PIL_FONT_CACHE = {}
_TEXT_STAMP_CACHE = {}


def _find_ttf(bold=True, devanagari=True):
    key = (bool(bold), bool(devanagari))
    if key in _FONT_FILE_CACHE:
        return _FONT_FILE_CACHE[key]
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    search_dirs = [
        os.environ.get("HORROR_FONTS_DIR") or "",
        os.path.join(repo_root, "fonts"),
        "/tmp/khula_workspace/fonts",
        "/tmp/fonts",
        "/tmp/dataset_assets/fonts",
        "/usr/share/fonts/truetype/noto",
        "/usr/share/fonts/noto",
    ]
    if devanagari:
        names = (
            ("NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Regular.ttf")
            if bold else ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf")
        )
    else:
        names = (
            ("NotoSans-Bold.ttf", "LiberationSerif-Bold.ttf", "NotoSans-Regular.ttf")
            if bold else ("NotoSans-Regular.ttf", "LiberationSerif-Regular.ttf", "NotoSans-Bold.ttf")
        )
    for d in search_dirs:
        if not d or not os.path.isdir(d):
            continue
        for fn in names:
            p = os.path.join(d, fn)
            if os.path.isfile(p):
                _FONT_FILE_CACHE[key] = p
                return p
    _FONT_FILE_CACHE[key] = None
    return None


def _get_pil_font(px_size, bold=True, devanagari=True):
    key = (int(px_size), bool(bold), bool(devanagari))
    if key in _PIL_FONT_CACHE:
        return _PIL_FONT_CACHE[key]
    ttf = _find_ttf(bold=bold, devanagari=devanagari) or _find_ttf(bold=bold, devanagari=not devanagari)
    if not ttf or _PILFont is None:
        return None
    fnt = _PILFont.truetype(ttf, max(8, int(px_size)))
    _PIL_FONT_CACHE[key] = fnt
    return fnt


def ink(ctx, lw=3.0, alpha=0.92):
    ctx.set_source_rgba(*INK, alpha)
    ctx.set_line_width(lw)
    ctx.stroke()


def rect(ctx, x, y, w, h, fill, lw=3.0, alpha=1.0):
    he._ink_rect(ctx, x, y, w, h, fill, lw, alpha)


def poly(ctx, pts, fill, lw=3.0, alpha=1.0):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(fill, alpha))
    ctx.fill_preserve()
    if lw:
        ink(ctx, lw)
    else:
        ctx.new_path()


def circle(ctx, x, y, r, fill, lw=3.0, alpha=1.0):
    ctx.arc(x, y, r, 0, TAU)
    ctx.set_source_rgba(*hex_rgba(fill, alpha))
    ctx.fill_preserve()
    if lw:
        ink(ctx, lw)
    else:
        ctx.new_path()


def ellipse(ctx, x, y, rx, ry, fill, lw=0.0, alpha=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1.0, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(*hex_rgba(fill, alpha))
    ctx.fill_preserve()
    if lw:
        ink(ctx, lw)
    else:
        ctx.new_path()


def line(ctx, x0, y0, x1, y1, color, lw=3.0, alpha=1.0):
    ctx.set_source_rgba(*hex_rgba(color, alpha))
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.stroke()


def glow(ctx, x, y, r, color, alpha=0.5, inner=0.0):
    """Soft radial light blob."""
    pat = cairo.RadialGradient(x, y, r * inner, x, y, r)
    r_, g_, b_ = hex_rgba(color)[:3]
    pat.add_color_stop_rgba(0.0, r_, g_, b_, alpha)
    pat.add_color_stop_rgba(0.55, r_, g_, b_, alpha * 0.35)
    pat.add_color_stop_rgba(1.0, r_, g_, b_, 0.0)
    ctx.set_source(pat)
    ctx.arc(x, y, r, 0, TAU)
    ctx.fill()


def vgrad(ctx, x, y, w, h, top, bottom, alpha=1.0):
    pat = cairo.LinearGradient(0, y, 0, y + h)
    pat.add_color_stop_rgba(0.0, *hex_rgba(top, alpha))
    pat.add_color_stop_rgba(1.0, *hex_rgba(bottom, alpha))
    ctx.set_source(pat)
    ctx.rectangle(x, y, w, h)
    ctx.fill()


def text(ctx, s, x, y, size, color="#FFFFFF", alpha=1.0, align="center", bold=True, outline=0.0,
         outline_color=(0, 0, 0), family=FONT):
    if not s:
        return 0.0
    s = str(s)
    has_deva = any("\u0900" <= ch <= "\u097F" for ch in s)

    # Render via HarfBuzz/Raqm (Pillow TrueType) so Hindi Devanagari conjuncts & matras shape accurately
    if _PILFont is not None:
        ss = 2 if size < 72 else 1
        fnt = _get_pil_font(round(size * ss), bold=bold, devanagari=has_deva)
        if fnt is not None:
            oc = tuple(int(max(0.0, min(1.0, c)) * 255) for c in outline_color[:3])
            sw = int(round(outline * 0.5 * ss)) if outline > 0 else 0
            ckey = (s, int(round(size * ss)), ss, color.upper(), bool(bold), has_deva, sw, oc)
            entry = _TEXT_STAMP_CACHE.get(ckey)
            if entry is None:
                if len(_TEXT_STAMP_CACHE) > 640:
                    _TEXT_STAMP_CACHE.clear()
                dummy = _PILImage.new("RGBA", (8, 8), (0, 0, 0, 0))
                dd = _PILDraw.Draw(dummy)
                bx0, by0, bx1, by1 = dd.textbbox((0, 0), s, font=fnt, anchor="ls", stroke_width=sw)
                pad = 4 * ss
                pw = max(4, (bx1 - bx0) + pad * 2)
                ph = max(4, (by1 - by0) + pad * 2)
                im = _PILImage.new("RGBA", (pw, ph), (0, 0, 0, 0))
                drw = _PILDraw.Draw(im)
                cr, cg, cb = (int(v * 255) for v in hex_rgba(color)[:3])
                ox, oy = -bx0 + pad, -by0 + pad
                if sw > 0:
                    drw.text(
                        (ox, oy), s, font=fnt, anchor="ls",
                        fill=(cr, cg, cb, 255), stroke_width=sw, stroke_fill=(*oc, 255),
                    )
                else:
                    drw.text((ox, oy), s, font=fnt, anchor="ls", fill=(cr, cg, cb, 255))
                arr = np.array(im, dtype=np.uint8)
                # RGBA -> premultiplied BGRA for Cairo FORMAT_ARGB32
                a_ch = arr[:, :, 3:4].astype(np.uint16)
                bgra = np.empty_like(arr)
                bgra[:, :, :3] = ((arr[:, :, 2::-1].astype(np.uint16) * a_ch + 127) // 255).astype(np.uint8)
                bgra[:, :, 3] = arr[:, :, 3]
                buf = bytearray(bgra.tobytes())
                surf = cairo.ImageSurface.create_for_data(
                    buf, cairo.FORMAT_ARGB32, pw, ph, pw * 4
                )
                logic_w = (bx1 - bx0) / float(ss)
                entry = (surf, buf, logic_w, (bx0 - pad) / float(ss), (by0 - pad) / float(ss), ss)
                _TEXT_STAMP_CACHE[ckey] = entry

            surf, _buf, logic_w, dx0, dy0, ss = entry
            tx = x - logic_w / 2.0 if align == "center" else (x - logic_w if align == "right" else x)
            ctx.save()
            ctx.translate(tx + dx0, y + dy0)
            if ss != 1:
                ctx.scale(1.0 / ss, 1.0 / ss)
            ctx.set_source_surface(surf, 0, 0)
            if alpha >= 0.999:
                ctx.paint()
            else:
                ctx.paint_with_alpha(max(0.0, min(1.0, alpha)))
            ctx.restore()
            return logic_w

    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    tw, _ = he._text_size(ctx, s)
    tx = x - tw / 2 if align == "center" else (x - tw if align == "right" else x)
    if outline:
        ctx.move_to(tx, y)
        ctx.text_path(s)
        ctx.set_source_rgba(*outline_color, alpha)
        ctx.set_line_width(outline)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    ctx.move_to(tx, y)
    ctx.set_source_rgba(*hex_rgba(color, alpha))
    ctx.show_text(s)
    return tw


def draw_rain(ctx, w, h, t, intensity=1.0, wind=-0.2, alpha=0.30, seed=1):
    """Two depth layers of slanted rain streaks (stage space)."""
    layers = [(int(190 * intensity), 1250.0, 30.0, alpha * 0.55, 1.2),
              (int(120 * intensity), 1900.0, 58.0, alpha, 1.8)]
    X = w + 600.0
    for layer, (count, speed, length, a, lw) in enumerate(layers):
        if count <= 0:
            continue
        ctx.set_line_width(lw)
        ctx.set_source_rgba(0.76, 0.84, 0.97, a)
        for i in range(count):
            s = (i * 7919 + seed * 104729 + layer * 31337) % 100000
            r1 = (s % 1000) / 1000.0
            r2 = ((s * 7) % 1000) / 1000.0
            r3 = ((s * 13) % 1000) / 1000.0
            sp = speed * (0.8 + 0.4 * r3)
            span = h + length * 2
            y = (r1 * span + t * sp) % span - length
            x = ((r2 * X + wind * y) % X) - 300.0
            ctx.move_to(x - wind * length, y - length)
            ctx.line_to(x, y)
        ctx.stroke()


def draw_rain_splashes(ctx, x0, x1, y0, y1, t, count=46, seed=3, alpha=0.34):
    for i in range(count):
        s = (i * 9301 + seed * 49297) % 233280
        rx = x0 + (s % 1000) / 1000.0 * (x1 - x0)
        ry = y0 + ((s * 7) % 1000) / 1000.0 * (y1 - y0)
        ph = (t * 2.3 + (s % 97) / 97.0) % 1.0
        rad = 5 + 26 * ph
        ctx.save()
        ctx.translate(rx, ry)
        ctx.scale(1.0, 0.26)
        ctx.arc(0, 0, rad, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(0.80, 0.88, 1.0, alpha * (1.0 - ph))
        ctx.set_line_width(1.6)
        ctx.stroke()


def draw_bike(ctx, x, y, scale=1.0, body="#B23A2E", t=0.0, light=0.0, facing="right", exhaust=0.0):
    """Simple cutout motorcycle. (x, y) = ground contact point under the engine."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale if facing == "right" else -scale, scale)
    # headlight beam
    if light > 0.01:
        pat = cairo.LinearGradient(96, -150, 96 + 620, -90)
        pat.add_color_stop_rgba(0.0, 1.0, 0.93, 0.70, 0.42 * light)
        pat.add_color_stop_rgba(1.0, 1.0, 0.93, 0.70, 0.0)
        ctx.set_source(pat)
        ctx.move_to(100, -158)
        ctx.line_to(96 + 640, -210)
        ctx.line_to(96 + 640, 10)
        ctx.line_to(100, -140)
        ctx.close_path()
        ctx.fill()
    # wheels (rotate physically with horizontal travel x so parked bikes stay still & moving bikes roll cleanly)
    wheel_rot = (x / max(1.0, 62.0 * scale)) * (1.0 if facing == "right" else -1.0)
    for wx in (-104, 104):
        circle(ctx, wx, -62, 62, "#0E0F12", 4.0)
        ctx.arc(wx, -62, 41, 0, TAU)
        ctx.set_source_rgba(*hex_rgba("#3D414A"))
        ctx.set_line_width(5.5)
        ctx.stroke()
        for k in range(6):
            a = k * TAU / 6 + wheel_rot
            ctx.move_to(wx, -62)
            ctx.line_to(wx + math.cos(a) * 38, -62 + math.sin(a) * 38)
        ctx.set_source_rgba(*hex_rgba("#5C616B"))
        ctx.set_line_width(2.2)
        ctx.stroke()
        circle(ctx, wx, -62, 11, "#8A8F96", 2.0)
    # engine, footpeg + exhaust
    poly(ctx, [(-46, -58), (44, -58), (58, -116), (-58, -116)], "#2B2E33", 3.0)
    rect(ctx, -152, -56, 152, 13, "#7C828A", 2.4)
    rect(ctx, -56, -68, 22, 7, "#16181C", 2.0)   # rider footpeg
    # tank / body
    ctx.move_to(-74, -122)
    ctx.curve_to(-40, -178, 34, -182, 76, -146)
    ctx.line_to(96, -116)
    ctx.line_to(-84, -108)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(body))
    ctx.fill_preserve()
    ink(ctx, 3.2)
    # subtle fuel tank stripe
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.16)
    ctx.set_line_width(4.0)
    ctx.move_to(-54, -142)
    ctx.curve_to(-18, -162, 26, -162, 62, -144)
    ctx.stroke()
    # seat + rear grab rail
    ctx.move_to(-158, -132)
    ctx.curve_to(-126, -156, -64, -152, -30, -136)
    ctx.line_to(-30, -114)
    ctx.line_to(-158, -114)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#19191C"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    line(ctx, -162, -134, -134, -146, "#666B74", 4.0)
    # rear fender + tail light
    ctx.move_to(-170, -116)
    ctx.curve_to(-150, -150, -110, -150, -96, -124)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(body))
    ctx.fill_preserve()
    ink(ctx, 2.6)
    rect(ctx, -176, -128, 16, 10, "#D62828", 2.0)
    # fork, instrument pod + handlebar + rear-view mirror
    line(ctx, 104, -62, 80, -176, "#9AA0A8", 9.0)
    rect(ctx, 74, -184, 20, 14, "#23262B", 2.2)
    line(ctx, 80, -176, 54, -194, "#2B2E33", 6.0)
    line(ctx, 80, -176, 96, -188, "#2B2E33", 5.5)
    line(ctx, 68, -186, 62, -210, "#464A52", 2.6)
    ellipse(ctx, 58, -214, 10, 6, "#2A2E35", 2.0)
    # headlight
    circle(ctx, 96, -152, 17, "#FFE9A8" if light > 0.01 else "#B8B29A", 3.0)
    if light > 0.01:
        glow(ctx, 100, -152, 90, "#FFE9A8", 0.5 * light)
    # exhaust puffs
    if exhaust > 0.01:
        for i in range(4):
            ph = (t * 1.6 + i * 0.25) % 1.0
            ctx.arc(-170 - ph * 90, -50 - ph * 26, 10 + ph * 26, 0, TAU)
            ctx.set_source_rgba(0.75, 0.76, 0.80, 0.30 * exhaust * (1 - ph))
            ctx.fill()
    ctx.restore()


def draw_stool(ctx, x, y, w=90, h=120, color="#5A3A26"):
    rect(ctx, x - w / 2, y - h, w, 18, color, 3.0)
    for lx in (x - w / 2 + 8, x + w / 2 - 20):
        rect(ctx, lx, y - h + 18, 12, h - 18, "#4A2E1A", 2.5)


def draw_bag(ctx, x, y, scale=1.0, color="#E4572E"):
    """Delivery bag standing on the floor."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.set_source_rgba(*hex_rgba("#2B2B2B"))
    ctx.set_line_width(4.0)
    ctx.move_to(-22, -86)
    ctx.curve_to(-18, -112, 18, -112, 22, -86)
    ctx.stroke()
    rect(ctx, -44, -88, 88, 88, color, 3.2)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.16)
    ctx.rectangle(-44, -88, 88, 12)
    ctx.fill()
    ctx.set_source_rgba(*hex_rgba("#2B2B2B"))
    ctx.rectangle(-44, -52, 88, 7)
    ctx.fill()
    ctx.restore()


def draw_iron_box(ctx, x, y, scale=1.0, open_=0.0):
    """Old iron document box. (x, y) = bottom centre."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    rect(ctx, -80, -78, 160, 78, "#3B4046", 3.4)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
    ctx.rectangle(-80, -78, 160, 10)
    ctx.fill()
    for rx in (-62, 44):
        rect(ctx, rx, -8, 18, 8, "#2A2E33", 2.0)
    # lid
    ctx.save()
    ctx.translate(-80, -78)
    ctx.rotate(-open_ * 1.15)
    rect(ctx, 0, -16, 160, 16, "#4A5057", 3.2)
    rect(ctx, 62, -6, 36, 12, "#8A8F96", 2.0)
    ctx.restore()
    if open_ > 0.05:
        # papers peeking out
        rect(ctx, -60, -92, 120, 16, "#E9E2CF", 2.0, alpha=min(1.0, open_ * 2))
    ctx.restore()


def draw_hanging_cloth(ctx, x, y, t, w=250, h=430, sway=1.0, color="#E9E6DF", alpha=1.0):
    """White cloth/dupatta hanging from a clothes rope at (x, y) with wooden pegs & soft folds."""
    s1 = math.sin(t * 1.7) * 24 * sway
    s2 = math.sin(t * 2.3 + 1.1) * 13 * sway
    # Clothesline rope with gentle sag across room
    ctx.set_source_rgba(*hex_rgba("#6B5A45", alpha))
    ctx.set_line_width(3.8)
    ctx.move_to(x - w / 2 - 160, y - 14)
    ctx.curve_to(x - 60, y + 3, x + 60, y + 3, x + w / 2 + 160, y - 14)
    ctx.stroke()

    # Draped white garment silhouette
    ctx.move_to(x - w * 0.44, y - 2)
    ctx.curve_to(x - w * 0.16, y + 6, x + w * 0.16, y + 6, x + w * 0.44, y - 2)
    ctx.curve_to(x + w * 0.48 + s2 * 0.5, y + h * 0.40, x + w * 0.46 + s1, y + h * 0.76, x + w * 0.38 + s1, y + h)
    ctx.curve_to(x + w * 0.16 + s1, y + h + 22, x - w * 0.16 + s1, y + h - 18, x - w * 0.40 + s1, y + h + 6)
    ctx.curve_to(x - w * 0.46 + s1 * 0.65, y + h * 0.72, x - w * 0.47 + s2 * 0.4, y + h * 0.36, x - w * 0.44, y - 2)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba(color, alpha))
    ctx.fill_preserve()
    ink(ctx, 3.0, alpha=0.92 * alpha)

    # Subtle fabric shadow folds & woven border stripe at bottom hem
    ctx.set_source_rgba(0.10, 0.11, 0.15, 0.22 * alpha)
    ctx.set_line_width(2.2)
    for k in (-0.25, -0.03, 0.21):
        ctx.move_to(x + k * w, y + 12)
        ctx.curve_to(
            x + k * w + s2 * 0.4, y + h * 0.42,
            x + k * w + s1 * 0.82, y + h * 0.74,
            x + k * w + s1, y + h - 14,
        )
        ctx.stroke()

    # Wooden clothes-pegs gripping top corners
    for px in (x - w * 0.34, x + w * 0.34):
        rect(ctx, px - 5, y - 14, 10, 24, "#8C6843", 2.0, alpha=alpha)


def draw_tube_light(ctx, x, y, t, length=300, on=1.0, flicker=0.0):
    if flicker > 0:
        on = on * (1.0 - flicker * (0.5 + 0.5 * math.sin(t * 31.0) * math.sin(t * 7.3)))
    rect(ctx, x - length / 2 - 10, y - 8, length + 20, 22, "#2A2C33", 2.5)
    rect(ctx, x - length / 2, y, length, 9, "#F4F7FF", 0.0, alpha=0.25 + 0.75 * on)
    if on > 0.02:
        glow(ctx, x, y + 10, 520, "#DCE8FF", 0.26 * on)


def draw_door(ctx, x, y, w, h, open_=0.0, number=None, hinge="right", color="#5A3A26", dark="#050506"):
    """Door in a wall. Returns the opening rect (x, y, w, h). The leaf swings toward the camera."""
    rect(ctx, x - 16, y - 16, w + 32, h + 16, "#33241B", 3.5)          # frame
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(*hex_rgba(dark))
    ctx.fill()
    leaf_w = w * (1.0 - 0.80 * open_)
    lx = x + w - leaf_w if hinge == "right" else x
    rect(ctx, lx, y, leaf_w, h, color, 3.2)
    he._draw_wood_grain(ctx, lx, y, leaf_w, h, horizontal=False, alpha=0.20)
    # panels
    for py, ph in ((y + 40, h * 0.34), (y + h * 0.48, h * 0.40)):
        rect(ctx, lx + leaf_w * 0.14, py, leaf_w * 0.72, ph, "#4C3020", 2.2, alpha=0.9)
    # handle
    hx = lx + 22 if hinge == "right" else lx + leaf_w - 22
    circle(ctx, hx, y + h * 0.52, 9, "#C9A24A", 2.2)
    if number and leaf_w > 70:
        ctx.rectangle(lx + leaf_w * 0.5 - 44, y + 86, 88, 46)
        ctx.set_source_rgba(*hex_rgba("#C9A24A"))
        ctx.fill_preserve()
        ink(ctx, 2.4)
        text(ctx, number, lx + leaf_w * 0.5, y + 121, 34, "#2A1A10")
    return (x, y, w, h)


def draw_glass(ctx, x, y, scale=1.0, tea=1.0):
    """Cutting-chai glass standing on a surface. (x, y) = bottom centre."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.move_to(-14, -40)
    ctx.line_to(14, -40)
    ctx.line_to(11, 0)
    ctx.line_to(-11, 0)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#C9D6DF", 0.55))
    ctx.fill_preserve()
    ink(ctx, 2.4)
    if tea > 0.01:
        ctx.move_to(-12, -30)
        ctx.line_to(12, -30)
        ctx.line_to(10, -2)
        ctx.line_to(-10, -2)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#B5651D", 0.95 * tea))
        ctx.fill()
    ctx.restore()
