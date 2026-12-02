"""Screen-space inserts (phone UI, photo, flashbacks) and title/chapter cards."""
import math

import horror_engine as he
from horror_engine import cairo, hex_rgba

from common import (TAU, ink, rect, poly, circle, ellipse, line, glow, vgrad, text,
                    draw_rain, draw_door, draw_hanging_cloth)

VW, VH = 1920, 1080


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _backdrop(ctx, T, top="#090C15", bottom="#151B2A", rain=0.5):
    vgrad(ctx, 0, 0, VW, VH, top, bottom)
    for i in range(7):
        cx = (i * 310 + 90) % VW
        cy = 160 + (i * 137) % 700
        glow(ctx, cx, cy, 150 + (i % 3) * 60, "#F2C14E" if i % 2 else "#7FB6FF", 0.06)
    if rain > 0:
        draw_rain(ctx, VW, VH, T, intensity=rain, alpha=0.13, seed=21)


def _phone(ctx, T, shake=0.0, tilt=-0.05, cx=960, cy=548, scale=1.0):
    ctx.save()
    ctx.translate(cx + math.sin(T * 61.0) * 7 * shake, cy + math.cos(T * 53.0) * 5 * shake)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)
    rrect(ctx, -300, -500, 600, 1000, 58)
    ctx.set_source_rgba(*hex_rgba("#0C0E13"))
    ctx.fill_preserve()
    ink(ctx, 5.0)
    rrect(ctx, -274, -470, 548, 940, 42)
    ctx.set_source_rgba(*hex_rgba("#F3EFE6"))
    ctx.fill()
    ctx.save()
    rrect(ctx, -274, -470, 548, 940, 42)
    ctx.clip()
    return ctx


def _hand(ctx, skin, sleeve, x=610, y=850, angle=-0.52, scale=1.55):
    he.draw_articulated_hand(ctx, x, y, angle=angle, scale=scale, skin=skin, sleeve=sleeve,
                             ink_outline=True)


def _status_bar(ctx, clock="12:47"):
    text(ctx, clock, -236, -424, 30, "#2A2A2A", align="left")
    rect(ctx, 178, -450, 56, 26, "#2A2A2A", 0.0, alpha=0.85)
    rect(ctx, 182, -446, 34, 18, "#F3EFE6", 0.0)
    rect(ctx, 234, -442, 5, 10, "#2A2A2A", 0.0)


def _typed(lines, n_chars):
    """Return the visible part of the note lines when n_chars characters have been typed."""
    out = []
    left = int(n_chars)
    for ln in lines:
        if left <= 0:
            break
        out.append(ln[:left])
        left -= len(ln)
    return out


def insert_phone_order(ctx, T, lines=(), typed=999.0, flat_pulse=0.0, ring=0.0, shake=0.0,
                       skin="#A46E4E", sleeve="#7A4A2E", clock="12:47", dim=0.0, tap=0.0, press=0.0,
                       size=33, step=50):
    """Delivery-app order card for Flat 304 with the customer note."""
    _backdrop(ctx, T)
    if ring > 0.01:
        he.draw_shockwave_rings(ctx, 960, 300, (T * 1.3) % 1.0, color_hex="#FFD166", ring_count=3)
    _phone(ctx, T, shake=shake)
    _status_bar(ctx, clock)
    # header
    rect(ctx, -274, -400, 548, 86, "#E4572E", 0.0)
    text(ctx, "NEW ORDER", 0, -340, 46, "#FFFFFF")
    # order card
    rrect(ctx, -236, -286, 472, 590, 26)
    ctx.set_source_rgba(*hex_rgba("#FFFFFF"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    text(ctx, "FLAT 304", 0, -160, 96 + 10 * flat_pulse, "#1E1E1E")
    text(ctx, "SHANTI NIWAS  |  3RD FLOOR", 0, -98, 25, "#6B6B6B")
    rect(ctx, -200, -66, 400, 3, "#E0DCD2", 0.0)
    text(ctx, "CUSTOMER NOTE", -200, -24, 24, "#8A8A8A", align="left")
    shown = _typed(lines, typed)
    y = 40
    for ln in shown:
        text(ctx, ln, -200, y, size, "#B3261E", align="left")
        y += step
    # buttons
    rrect(ctx, -216, 206, 200, 70, 22)
    ctx.set_source_rgba(*hex_rgba("#2E9E5B"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    text(ctx, "ACCEPT", -116, 254, 32, "#FFFFFF")
    rrect(ctx, 16, 206, 200, 70, 22)
    ctx.set_source_rgba(*hex_rgba("#C9C4B8"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    text(ctx, "SKIP", 116, 254, 32, "#2A2A2A")
    if press > 0.01:
        rrect(ctx, 16, 206, 200, 70, 22)
        ctx.set_source_rgba(*hex_rgba("#6E6A60", 0.75 * press))
        ctx.fill()
        text(ctx, "SKIP", 116, 254, 32, "#FFFFFF", alpha=press)
    if tap > 0.01:
        for q in range(2):
            ph = (tap + q * 0.5) % 1.0
            ctx.arc(116, 241, 24 + ph * 70, 0, TAU)
            ctx.set_source_rgba(0.12, 0.12, 0.12, 0.55 * (1 - ph) * min(1.0, tap * 3))
            ctx.set_line_width(6.0)
            ctx.stroke()
        ctx.arc(116, 241, 20, 0, TAU)
        ctx.set_source_rgba(0.12, 0.12, 0.12, 0.35 * min(1.0, tap * 3))
        ctx.fill()
    if dim > 0.01:
        ctx.set_source_rgba(0.0, 0.0, 0.0, dim)
        ctx.rectangle(-274, -470, 548, 940)
        ctx.fill()
    ctx.restore()   # clip
    ctx.restore()   # phone transform
    _hand(ctx, skin, sleeve, x=640, y=930, angle=-0.55)
    he.draw_vignette(ctx, VW, VH, strength=0.62)


def insert_phone_call(ctx, T, state="calling", label="FLAT 304", voice=0.0, pulse=0.0,
                      skin="#A46E4E", sleeve="#7A4A2E", avatar="304"):
    """Call screen. state: calling | connected | ended | off."""
    _backdrop(ctx, T, top="#070910", bottom="#10131C", rain=0.35)
    _phone(ctx, T, shake=0.0)
    _status_bar(ctx, "12:49")
    rect(ctx, -274, -470, 548, 940, "#10131C", 0.0)
    _status_bar(ctx, "12:49")
    text(ctx, "12:49", -236, -424, 30, "#E8E8E8", align="left")
    circle(ctx, 0, -250, 92, "#2A2F3A", 3.0)
    text(ctx, avatar, 0, -226, 70 if len(avatar) <= 3 else 52, "#E8E8E8")
    text(ctx, label, 0, -96, 54, "#FFFFFF")
    msg = {"calling": "CALLING...", "connected": "CONNECTED", "ended": "CALL ENDED", "off": "NUMBER SWITCHED OFF"}[state]
    col = {"calling": "#FFD166", "connected": "#7CE38B", "ended": "#E63946", "off": "#E63946"}[state]
    text(ctx, msg, 0, -36, 34, col)
    if state == "calling":
        for k in range(3):
            ph = (T * 0.9 + k / 3.0) % 1.0
            ctx.arc(0, -250, 96 + ph * 150, 0, TAU)
            ctx.set_source_rgba(*hex_rgba("#FFD166", 0.45 * (1 - ph)))
            ctx.set_line_width(4.0)
            ctx.stroke()
    if state == "connected":
        for k in range(28):
            hh = 16 + 110 * voice * abs(math.sin(T * (7.0 + k * 0.7) + k * 1.3))
            rect(ctx, -238 + k * 17, 150 - hh / 2, 9, hh, "#7CE38B", 0.0)
    circle(ctx, 0, 372, 56, "#E63946", 3.5)
    rect(ctx, -26, 364, 52, 16, "#FFFFFF", 0.0)
    ctx.restore()
    ctx.restore()
    _hand(ctx, skin, sleeve)
    if pulse > 0.01:
        ctx.set_source_rgba(0.75, 0.05, 0.08, 0.28 * pulse)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()
    he.draw_vignette(ctx, VW, VH, strength=0.66)


def insert_photo(ctx, T, megha, man, holder=None):
    """Vivek's phone showing a photo of Megha with a man."""
    _backdrop(ctx, T, top="#0B0E16", bottom="#1A2030", rain=0.0)
    _phone(ctx, T, tilt=0.04, cx=980, cy=560, scale=1.02)
    rect(ctx, -274, -470, 548, 940, "#10131C", 0.0)
    _status_bar(ctx, "9:12")
    text(ctx, "9:12", -236, -424, 30, "#E8E8E8", align="left")
    # photo frame
    ctx.save()
    rrect(ctx, -236, -372, 472, 560, 20)
    ctx.clip()
    vgrad(ctx, -236, -372, 472, 560, "#9CC3E6", "#D9E6C8")
    rect(ctx, -236, 60, 472, 130, "#6E8B5A", 0.0)
    circle(ctx, 150, -250, 46, "#FFE9A8", 0.0)
    he.draw_full_body_puppet_34(ctx, -74, 186, scale=0.62, t=T, facing="right", posture="standing",
                                pose="idle", emotion="smile", cast_shadow=False, **megha)
    he.draw_full_body_puppet_34(ctx, 92, 186, scale=0.66, t=T, facing="left", posture="standing",
                                pose="idle", emotion="smile", cast_shadow=False, **man)
    ctx.restore()
    rrect(ctx, -236, -372, 472, 560, 20)
    ink(ctx, 3.5)
    text(ctx, "MEGHA", -220, 250, 44, "#FFFFFF", align="left")
    text(ctx, "with a man", -220, 298, 28, "#B8B8B8", align="left", bold=False)
    # little heart
    ctx.move_to(196, 250)
    ctx.curve_to(170, 222, 150, 252, 196, 288)
    ctx.curve_to(242, 252, 222, 222, 196, 250)
    ctx.set_source_rgba(*hex_rgba("#E63946"))
    ctx.fill()
    ctx.restore()
    ctx.restore()
    hand = holder or man                      # whose hand holds the phone (Vivek's, not the man in the photo)
    _hand(ctx, hand.get("skin", "#784A30"), hand.get("outfit", "#3B334D"), x=560, y=985, angle=-0.62)
    he.draw_vignette(ctx, VW, VH, strength=0.66)


def insert_feet(ctx, T, reveal=1.0, sway=1.0):
    """Balwinder's memory: two feet hanging in the dark doorway, not touching the floor."""
    vgrad(ctx, 0, 0, VW, VH, "#0A0A10", "#040406")
    # wall + doorway
    rect(ctx, 0, 0, VW, 900, "#121118", 0.0)
    he.draw_wall_texture(ctx, 0, 0, VW, 900, seed=41, alpha=0.08)
    rect(ctx, 560, 90, 800, 820, "#2A1C14", 4.0)
    ctx.rectangle(600, 130, 720, 770)
    ctx.set_source_rgba(*hex_rgba("#020203"))
    ctx.fill()
    # floor
    rect(ctx, 0, 900, VW, 180, "#0D0C10", 3.5)
    # cold light from above inside the doorway
    glow(ctx, 960, 240, 620, "#9FB8FF", 0.20 * reveal)
    s = math.sin(T * 1.4) * 16 * sway
    # the white kurta hanging
    ctx.move_to(800, 130)
    ctx.line_to(1120, 130)
    ctx.curve_to(1130 + s * 0.3, 380, 1150 + s, 560, 1128 + s, 690)
    ctx.curve_to(1040 + s, 716, 880 + s, 708, 792 + s, 694)
    ctx.curve_to(770 + s, 560, 790 + s * 0.3, 380, 800, 130)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#DAD7D0", reveal))
    ctx.fill_preserve()
    ink(ctx, 3.5)
    ctx.set_source_rgba(0.1, 0.1, 0.12, 0.25 * reveal)
    ctx.set_line_width(2.6)
    for k in (-110, -30, 60, 130):
        ctx.move_to(960 + k, 150)
        ctx.curve_to(960 + k + s * 0.3, 380, 960 + k + s * 0.8, 560, 960 + k + s, 690)
        ctx.stroke()
    # two dangling feet, clearly above the floor
    for fx in (-44, 44):
        ctx.save()
        ctx.translate(960 + fx + s, 706)
        ctx.rotate(s * 0.004)
        ellipse(ctx, 0, 30, 22, 46, "#B88262", 3.0, alpha=reveal)
        ellipse(ctx, 0, 70, 26, 13, "#B88262", 3.0, alpha=reveal)
        ctx.restore()
    # floor shadow far below the feet
    ellipse(ctx, 960 + s, 912, 150, 14, "#000000", alpha=0.55 * reveal)
    # the gap marker: faint dotted line between feet and floor
    ctx.set_source_rgba(0.75, 0.82, 1.0, 0.22 * reveal)
    ctx.set_line_width(2.0)
    ctx.set_dash([6, 12])
    ctx.move_to(900, 800)
    ctx.line_to(1020, 800)
    ctx.stroke()
    ctx.set_dash([])
    he.draw_floating_particles(ctx, VW, VH, T, count=30, color_hex="#C8D4FF", mode="dust", alpha_scale=0.35)
    # door leaf ajar on the left
    rect(ctx, 600, 130, 170, 770, "#3A261A", 3.5)
    he._draw_wood_grain(ctx, 600, 130, 170, 770, horizontal=False, alpha=0.2)
    he.draw_vignette(ctx, VW, VH, strength=0.78)
    if reveal < 0.99:
        ctx.set_source_rgba(0, 0, 0, 1 - reveal)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()


def insert_tap(ctx, T, flow=1.0):
    """Cutaway: a tap running in the dark bathroom of 304."""
    vgrad(ctx, 0, 0, VW, VH, "#0D1014", "#06080A")
    # tiles
    ctx.set_source_rgba(0.5, 0.56, 0.6, 0.10)
    ctx.set_line_width(2.0)
    for x in range(0, VW + 120, 120):
        ctx.move_to(x, 0)
        ctx.line_to(x, 760)
        ctx.stroke()
    for y in range(0, 780, 120):
        ctx.move_to(0, y)
        ctx.line_to(VW, y)
        ctx.stroke()
    # basin
    rrect(ctx, 560, 700, 800, 150, 40)
    ctx.set_source_rgba(*hex_rgba("#B9C2CA"))
    ctx.fill_preserve()
    ink(ctx, 4.0)
    rrect(ctx, 600, 716, 720, 70, 26)
    ctx.set_source_rgba(*hex_rgba("#7E8891"))
    ctx.fill()
    # tap
    rect(ctx, 930, 420, 60, 150, "#8A8F96", 3.5)
    rrect(ctx, 930, 400, 190, 54, 20)
    ctx.set_source_rgba(*hex_rgba("#9AA3AD"))
    ctx.fill_preserve()
    ink(ctx, 3.5)
    circle(ctx, 960, 386, 34, "#8A8F96", 3.5)
    # water stream
    if flow > 0.01:
        wv = 5 * math.sin(T * 9.0)
        pat = cairo.LinearGradient(1090, 0, 1150, 0)
        pat.add_color_stop_rgba(0.0, 0.75, 0.88, 1.0, 0.25 * flow)
        pat.add_color_stop_rgba(0.5, 0.90, 0.96, 1.0, 0.80 * flow)
        pat.add_color_stop_rgba(1.0, 0.75, 0.88, 1.0, 0.25 * flow)
        ctx.set_source(pat)
        ctx.move_to(1094, 454)
        ctx.line_to(1146, 454)
        ctx.line_to(1150 + wv, 750)
        ctx.line_to(1090 + wv, 750)
        ctx.close_path()
        ctx.fill()
        for k in range(9):
            ph = (T * 2.4 + k / 9.0) % 1.0
            ctx.arc(1120 + math.sin(k * 2.1) * 60 * ph, 748 - 70 * math.sin(ph * math.pi), 5 + 6 * (1 - ph), 0, TAU)
            ctx.set_source_rgba(0.85, 0.93, 1.0, 0.5 * flow * (1 - ph))
            ctx.fill()
    glow(ctx, 1120, 620, 520, "#9FC4FF", 0.12)
    he.draw_vignette(ctx, VW, VH, strength=0.74)


# ----------------------------------------------------------------------------------------------
# Title + chapter cards
# ----------------------------------------------------------------------------------------------
def card_title(ctx, T, dur=3.0):
    p = max(0.0, min(1.0, T / dur))
    vgrad(ctx, 0, 0, VW, VH, "#06060A", "#150A0D")
    # door on the right, slowly creaking open with a cold light slit
    op = 0.10 + 0.34 * he.ease_in_out(p)
    x, y, w, h = 1290, 150, 380, 800
    rect(ctx, x - 18, y - 18, w + 36, h + 18, "#2A1C14", 4.0)
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(*hex_rgba("#020203"))
    ctx.fill()
    glow(ctx, x + 40, y + h * 0.5, 520, "#BFD2FF", 0.26)
    leaf_w = w * (1.0 - 0.80 * op)
    rect(ctx, x + w - leaf_w, y, leaf_w, h, "#4E3324", 3.5)
    he._draw_wood_grain(ctx, x + w - leaf_w, y, leaf_w, h, horizontal=False, alpha=0.2)
    circle(ctx, x + w - leaf_w + 24, y + h * 0.52, 10, "#C9A24A", 2.5)
    rect(ctx, 560, 950, 1100, 14, "#1A1214", 0.0)
    # title text (left)
    a1 = he.ease_out(min(1.0, p * 3.0))
    a2 = he.ease_out(max(0.0, min(1.0, (p - 0.18) * 3.0)))
    a3 = he.ease_out(max(0.0, min(1.0, (p - 0.38) * 3.0)))
    text(ctx, "KHULA", 150, 430, 210, "#E63946", alpha=a1, align="left", outline=14)
    text(ctx, "DARWAZA", 150, 640, 210, "#F1EBDD", alpha=a2, align="left", outline=14)
    rect(ctx, 156, 700, 520 * a3, 10, "#E63946", 0.0, alpha=a3)
    text(ctx, "PART 1", 156, 790, 74, "#F1EBDD", alpha=a3, align="left")
    draw_rain(ctx, VW, VH, T, intensity=0.8, alpha=0.16, seed=31)
    he.draw_vignette(ctx, VW, VH, strength=0.70)


def card_chapter(ctx, progress, prev_label, teaser, next_title, T=0.0):
    he.draw_radial_spotlight(ctx, VW, VH, VW / 2, VH / 2, inner_hex="#3A0C10", outer_hex="#070507", radius=860)
    # door motif: a tall door ajar, breathing open
    x, y, w, h = 960 - 86, 742, 172, 250
    op = 0.22 + 0.16 * math.sin(T * 2.2)
    rect(ctx, x - 10, y - 10, w + 20, h + 10, "#3A1518", 3.0)
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(*hex_rgba("#050304"))
    ctx.fill()
    glow(ctx, x + 30, y + h * 0.5, 240, "#E63946", 0.10 + 0.05 * math.sin(T * 2.2))
    leaf_w = w * (1.0 - 0.8 * op)
    rect(ctx, x + w - leaf_w, y, leaf_w, h, "#5A1E22", 2.5)
    circle(ctx, x + w - leaf_w + 14, y + h * 0.52, 6, "#C9A24A", 2.0)
    # text
    a1 = he.ease_out(min(1.0, progress * 3.0))
    text(ctx, prev_label, 960, 300, 46, "#C9B8B8", alpha=a1 * 0.85)
    if progress > 0.18:
        a2 = he.ease_out(min(1.0, (progress - 0.18) * 3.2))
        text(ctx, teaser, 960, 420, 60, "#F5F5F5", alpha=a2)
    if progress > 0.42:
        a3 = he.ease_out(min(1.0, (progress - 0.42) * 3.2))
        text(ctx, next_title, 960, 610 + (1 - a3) * 18, 132, "#E63946", alpha=a3, outline=12)
        rect(ctx, 960 - 420 * a3, 650, 840 * a3, 5, "#E63946", 0.0, alpha=0.85 * a3)
    he.draw_vignette(ctx, VW, VH, strength=0.74)
    fade = 1.0 - he.ease_out(min(1.0, progress * 7.0))
    fade = max(fade, he.ease_in_out(max(0.0, (progress - 0.93) / 0.07)))
    if fade > 0.01:
        ctx.set_source_rgba(0, 0, 0, fade)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()
