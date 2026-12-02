"""Screen-space inserts (phone UI, photo, flashbacks, bathroom tap) and Hindi Devanagari title/chapter cards."""
import math

import horror_engine as he
from horror_engine import cairo, hex_rgba

from common import (TAU, ink, rect, poly, circle, ellipse, line, glow, vgrad, text,
                    draw_rain)

VW, VH = 1920, 1080

# Combining Devanagari marks so typing animations never cut mid-akshara/conjunct
_DEVA_COMBINING = frozenset(
    chr(c) for c in list(range(0x0900, 0x0904)) + [0x093A, 0x093B, 0x093C] + list(range(0x093E, 0x0958)) + [0x0962, 0x0963]
)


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


def _phone_back_cradle(ctx, skin, sleeve, cx=960, cy=548, tilt=-0.04, scale=1.0, shake_dx=0.0, shake_dy=0.0):
    """Draw forearm, jacket cuff, and back palm cradling the smartphone BEFORE the phone body."""
    sr, sg, sb, _ = hex_rgba(skin)
    slr, slg, slb, _ = hex_rgba(sleeve)
    ctx.save()
    ctx.translate(cx + shake_dx, cy + shake_dy)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)

    # Palm heel & wrist behind lower-left of phone
    ctx.move_to(-340, 250)
    ctx.curve_to(-310, 170, -240, 140, -140, 160)
    ctx.line_to(260, 180)
    ctx.curve_to(325, 220, 315, 340, 240, 410)
    ctx.line_to(-220, 470)
    ctx.line_to(-390, 390)
    ctx.close_path()
    ctx.set_source_rgba(sr * 0.86, sg * 0.86, sb * 0.86, 1.0)
    ctx.fill_preserve()
    ink(ctx, 3.6)

    # Tapered sleeve entering from bottom-left
    ctx.move_to(-760, 660)
    ctx.curve_to(-590, 540, -450, 430, -345, 325)
    ctx.curve_to(-300, 355, -265, 405, -245, 455)
    ctx.curve_to(-365, 555, -510, 660, -640, 760)
    ctx.close_path()
    lg = cairo.LinearGradient(-620, 520, -280, 440)
    lg.add_color_stop_rgba(0.0, slr * 0.72, slg * 0.72, slb * 0.72, 1.0)
    lg.add_color_stop_rgba(1.0, min(1.0, slr * 1.12), min(1.0, slg * 1.12), min(1.0, slb * 1.12), 1.0)
    ctx.set_source(lg)
    ctx.fill_preserve()
    ink(ctx, 4.0)
    ctx.restore()


def _phone_front_fingers(ctx, skin, cx=960, cy=548, tilt=-0.04, scale=1.0, shake_dx=0.0, shake_dy=0.0, tap_reach=0.0):
    """Draw 4 sculpted fingertips wrapping the right bezel + opposable thumb on the left bezel."""
    sr, sg, sb, _ = hex_rgba(skin)
    ctx.save()
    ctx.translate(cx + shake_dx, cy + shake_dy)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)

    # Four wrapped fingertips along the right edge of the phone (index -> little)
    tips = [
        (308, -28, 62, 23, 0.08, 1.00),   # Index fingertip
        (312, 48,  68, 24, 0.04, 0.97),   # Middle fingertip
        (310, 124, 62, 23, 0.00, 0.93),   # Ring fingertip
        (304, 196, 52, 20, -0.05, 0.89),  # Little fingertip
    ]
    for rx_edge, fy, flen, fwid, fang, sh in tips:
        ctx.save()
        ctx.translate(rx_edge, fy)
        ctx.rotate(fang)
        # Wrapped distal+middle phalanx curving around right bezel
        ctx.move_to(12, -fwid)
        ctx.curve_to(-flen * 0.45, -fwid, -flen, -fwid * 0.78, -flen, 0)
        ctx.curve_to(-flen, fwid * 0.78, -flen * 0.45, fwid, 12, fwid)
        ctx.curve_to(24, fwid * 0.65, 24, -fwid * 0.65, 12, -fwid)
        ctx.close_path()
        ctx.set_source_rgba(min(1.0, sr * sh), min(1.0, sg * sh), min(1.0, sb * sh), 1.0)
        ctx.fill_preserve()
        ink(ctx, 3.0)
        # Subtle fingernail near tip
        ctx.save()
        ctx.translate(-flen + 16, 0)
        ctx.scale(11, fwid * 0.52)
        ctx.arc(0, 0, 1.0, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(min(1.0, sr * 1.15 + 0.08), min(1.0, sg * 1.12 + 0.06), min(1.0, sb * 1.10 + 0.06), 0.68)
        ctx.fill()
        ctx.restore()

    # Opposable thumb wrapping from left bezel (flexes naturally onto left 'छोड़ें' button when tap_reach > 0)
    tr = max(0.0, min(1.0, tap_reach))
    tx_tip = -238 + tr * 112
    ty_tip = 198 + tr * 44
    ctx.move_to(-348 + tr * 28, 345)
    ctx.curve_to(-354 + tr * 34, 265, -318 + tr * 52, 205, tx_tip, ty_tip - 24)
    ctx.curve_to(tx_tip + 34, ty_tip - 22, tx_tip + 36, ty_tip + 22, tx_tip + 2, ty_tip + 27)
    ctx.curve_to(-272 + tr * 46, 275, -285 + tr * 28, 345, -295 + tr * 24, 395)
    ctx.close_path()
    ctx.set_source_rgba(min(1.0, sr * 1.03), min(1.0, sg * 1.03), min(1.0, sb * 1.03), 1.0)
    ctx.fill_preserve()
    ink(ctx, 3.2)
    # Thumb nail
    ctx.save()
    ctx.translate(tx_tip + 8, ty_tip + 2)
    ctx.rotate(-0.18)
    ctx.scale(13, 10)
    ctx.arc(0, 0, 1.0, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(min(1.0, sr * 1.16 + 0.08), min(1.0, sg * 1.12 + 0.06), min(1.0, sb * 1.10 + 0.06), 0.68)
    ctx.fill()

    ctx.restore()


def _phone(ctx, T, shake=0.0, tilt=-0.04, cx=960, cy=548, scale=1.0):
    sdx = math.sin(T * 61.0) * 7 * shake
    sdy = math.cos(T * 53.0) * 5 * shake
    ctx.save()
    ctx.translate(cx + sdx, cy + sdy)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)

    # Soft drop shadow onto palm
    rrect(ctx, -294, -492, 604, 1004, 58)
    ctx.set_source_rgba(0, 0, 0, 0.36)
    ctx.fill()

    # Outer chassis
    rrect(ctx, -300, -500, 600, 1000, 58)
    ctx.set_source_rgba(*hex_rgba("#10141C"))
    ctx.fill_preserve()
    ink(ctx, 4.8)

    # Metallic inner rim highlight
    rrect(ctx, -293, -493, 586, 986, 53)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.10)
    ctx.set_line_width(2.0)
    ctx.stroke()

    # Screen glass
    rrect(ctx, -274, -470, 548, 940, 42)
    ctx.set_source_rgba(*hex_rgba("#F3EFE6"))
    ctx.fill()

    # Earpiece speaker pill
    rrect(ctx, -46, -488, 92, 8, 4)
    ctx.set_source_rgba(0.24, 0.27, 0.32, 0.9)
    ctx.fill()

    ctx.save()
    rrect(ctx, -274, -470, 548, 940, 42)
    ctx.clip()
    return sdx, sdy


def _status_bar(ctx, clock="१२:४७", dark_bg=False):
    col = "#EAECEF" if dark_bg else "#2A2A2A"
    bg_fill = "#10131C" if dark_bg else "#F3EFE6"
    text(ctx, clock, -234, -422, 28, col, align="left")
    # Signal bars
    for i in range(4):
        bh = 7 + i * 4
        rect(ctx, 136 + i * 9, -425 - bh, 6, bh, col, 0.0, alpha=0.85)
    # Battery icon
    rect(ctx, 182, -446, 52, 23, col, 0.0, alpha=0.85)
    rect(ctx, 185, -443, 34, 17, bg_fill, 0.0)
    rect(ctx, 187, -441, 24, 13, col, 0.0)
    rect(ctx, 234, -439, 4, 9, col, 0.0)


def _typed(lines, n_chars):
    """Devanagari-akshara-safe typing slice so half-conjuncts/matras never flicker."""
    out = []
    left = int(n_chars)
    for ln in lines:
        if left <= 0:
            break
        if left >= len(ln):
            out.append(ln)
            left -= len(ln)
        else:
            end = left
            while end < len(ln) and (ln[end] in _DEVA_COMBINING or (end > 0 and ln[end - 1] == "\u094D")):
                end += 1
            out.append(ln[:end])
            left = 0
    return out


def _hindi_digits(s):
    return str(s).translate(str.maketrans("0123456789", "०१२३४५६७८९"))


def insert_phone_order(ctx, T, lines=(), typed=999.0, flat_pulse=0.0, ring=0.0, shake=0.0,
                       skin="#A46E4E", sleeve="#1F5F7A", clock="12:47", dim=0.0, tap=0.0, press=0.0,
                       size=33, step=52):
    """Delivery-app order card for Flat 304 in clean Hindi Devanagari."""
    _backdrop(ctx, T)
    if ring > 0.01:
        he.draw_shockwave_rings(ctx, 960, 300, (T * 1.3) % 1.0, color_hex="#FFD166", ring_count=3)
    sdx = math.sin(T * 61.0) * 7 * shake
    sdy = math.cos(T * 53.0) * 5 * shake
    _phone_back_cradle(ctx, skin, sleeve, cx=960, cy=548, tilt=-0.04, scale=1.0, shake_dx=sdx, shake_dy=sdy)
    _phone(ctx, T, shake=shake, tilt=-0.04)
    _status_bar(ctx, _hindi_digits(clock), dark_bg=False)

    # Top delivery header
    rect(ctx, -274, -400, 548, 86, "#E4572E", 0.0)
    text(ctx, "नया ऑर्डर", 0, -342, 44, "#FFFFFF")

    # White order card
    rrect(ctx, -238, -286, 476, 594, 26)
    ctx.set_source_rgba(*hex_rgba("#FFFFFF"))
    ctx.fill_preserve()
    ink(ctx, 3.0)

    text(ctx, "फ़्लैट ३०४", 0, -168, 82 + 8 * flat_pulse, "#1E1E1E")
    text(ctx, "शांति निवास  •  तीसरी मंज़िल", 0, -104, 27, "#5E5E5E", bold=False)
    rect(ctx, -202, -72, 404, 3, "#E0DCD2", 0.0)
    text(ctx, "ग्राहक का संदेश :", -200, -28, 25, "#7A7A7A", align="left")

    shown = _typed(lines, typed)
    y = 36
    for ln in shown:
        text(ctx, ln, -200, y, size, "#B3261E", align="left")
        y += step

    # Skip (left, right under left thumb) / Accept (right, primary action) buttons in Hindi
    rrect(ctx, -214, 208, 198, 72, 22)
    ctx.set_source_rgba(*hex_rgba("#C9C4B8"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    text(ctx, "छोड़ें", -115, 255, 33, "#2A2A2A")

    rrect(ctx, 16, 208, 198, 72, 22)
    ctx.set_source_rgba(*hex_rgba("#2E9E5B"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    text(ctx, "स्वीकार", 115, 255, 33, "#FFFFFF")

    if press > 0.01:
        rrect(ctx, -214, 208, 198, 72, 22)
        ctx.set_source_rgba(*hex_rgba("#6E6A60", 0.78 * press))
        ctx.fill()
        text(ctx, "छोड़ें", -115, 255, 33, "#FFFFFF", alpha=press)

    if tap > 0.01:
        for q in range(2):
            ph = (tap + q * 0.5) % 1.0
            ctx.arc(-115, 244, 24 + ph * 68, 0, TAU)
            ctx.set_source_rgba(0.12, 0.12, 0.12, 0.52 * (1 - ph) * min(1.0, tap * 3))
            ctx.set_line_width(5.5)
            ctx.stroke()
        ctx.arc(-115, 244, 18, 0, TAU)
        ctx.set_source_rgba(0.12, 0.12, 0.12, 0.32 * min(1.0, tap * 3))
        ctx.fill()

    if dim > 0.01:
        ctx.set_source_rgba(0.0, 0.0, 0.0, dim)
        ctx.rectangle(-274, -470, 548, 940)
        ctx.fill()

    ctx.restore()   # clip
    ctx.restore()   # phone transform
    tap_r = max(min(1.0, tap * 2.5), press * 0.85)
    _phone_front_fingers(ctx, skin, cx=960, cy=548, tilt=-0.04, scale=1.0, shake_dx=sdx, shake_dy=sdy, tap_reach=tap_r)
    he.draw_vignette(ctx, VW, VH, strength=0.62)


def insert_phone_call(ctx, T, state="calling", label="फ़्लैट ३०४", voice=0.0, pulse=0.0,
                      skin="#A46E4E", sleeve="#1F5F7A", avatar="३०४"):
    """Call screen in Hindi Devanagari. state: calling | connected | ended | off."""
    _backdrop(ctx, T, top="#070910", bottom="#10131C", rain=0.35)
    _phone_back_cradle(ctx, skin, sleeve, cx=960, cy=548, tilt=-0.04, scale=1.0)
    _phone(ctx, T, shake=0.0, tilt=-0.04)
    rect(ctx, -274, -470, 548, 940, "#10131C", 0.0)
    _status_bar(ctx, "१२:४९", dark_bg=True)

    circle(ctx, 0, -246, 92, "#242A36", 3.0)
    text(ctx, avatar, 0, -222, 64 if len(avatar) <= 4 else 48, "#EAECEF")
    text(ctx, label, 0, -92, 52, "#FFFFFF")

    msg = {
        "calling": "कॉल लग रही है...",
        "connected": "कॉल चालू",
        "ended": "कॉल समाप्त",
        "off": "नंबर बंद है",
    }[state]
    col = {
        "calling": "#FFD166",
        "connected": "#7CE38B",
        "ended": "#E63946",
        "off": "#E63946",
    }[state]
    text(ctx, msg, 0, -30, 34, col)

    if state == "calling":
        for k in range(3):
            ph = (T * 0.9 + k / 3.0) % 1.0
            ctx.arc(0, -246, 96 + ph * 145, 0, TAU)
            ctx.set_source_rgba(*hex_rgba("#FFD166", 0.44 * (1 - ph)))
            ctx.set_line_width(4.0)
            ctx.stroke()

    if state == "connected":
        for k in range(28):
            hh = 14 + 106 * voice * abs(math.sin(T * (7.0 + k * 0.7) + k * 1.3))
            rect(ctx, -238 + k * 17, 148 - hh / 2, 9, hh, "#7CE38B", 0.0)

    # Red hang-up button with phone handset icon
    circle(ctx, 0, 368, 56, "#E63946", 3.5)
    ctx.set_source_rgba(1, 1, 1, 0.95)
    ctx.set_line_width(8.5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(0, 382, 26, math.pi * 1.18, math.pi * 1.82)
    ctx.stroke()

    ctx.restore()
    ctx.restore()
    _phone_front_fingers(ctx, skin, cx=960, cy=548, tilt=-0.04, scale=1.0)
    if pulse > 0.01:
        ctx.set_source_rgba(0.75, 0.05, 0.08, 0.28 * pulse)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()
    he.draw_vignette(ctx, VW, VH, strength=0.66)


def insert_photo(ctx, T, megha, man, holder=None):
    """Vivek's phone gallery showing a candid photo of Megha with another man (zero English text)."""
    _backdrop(ctx, T, top="#0B0E16", bottom="#1A2030", rain=0.0)
    hand = holder or man
    h_skin = hand.get("skin", "#784A30")
    h_sleeve = hand.get("outfit", "#3B334D")

    _phone_back_cradle(ctx, h_skin, h_sleeve, cx=960, cy=548, tilt=0.03, scale=1.02)
    _phone(ctx, T, tilt=0.03, cx=960, cy=548, scale=1.02)
    rect(ctx, -274, -470, 548, 940, "#10131C", 0.0)
    _status_bar(ctx, "०९:१२", dark_bg=True)

    # Clean Hindi gallery top bar
    text(ctx, "‹  फ़ोटो", -232, -372, 30, "#EAECEF", align="left")

    # Outdoor sunlit photograph frame
    ctx.save()
    rrect(ctx, -238, -340, 476, 610, 20)
    ctx.clip()
    vgrad(ctx, -238, -340, 476, 610, "#9CC3E6", "#D9E6C8")
    # Distant park trees & grass
    for tx, tr in ((-180, 74), (-70, 62), (175, 80)):
        circle(ctx, tx, 82, tr, "#5C7D4C", 0.0, alpha=0.72)
    rect(ctx, -238, 108, 476, 170, "#6E8B5A", 0.0)
    circle(ctx, 154, -238, 42, "#FFE9A8", 0.0)

    he.draw_full_body_puppet_34(
        ctx, -68, 250, scale=0.70, t=T, facing="right", posture="standing",
        pose="idle", emotion="smile", cast_shadow=False, **megha
    )
    he.draw_full_body_puppet_34(
        ctx, 84, 250, scale=0.74, t=T, facing="left", posture="standing",
        pose="idle", emotion="smile", cast_shadow=False, **man
    )
    ctx.restore()
    rrect(ctx, -238, -340, 476, 610, 20)
    ink(ctx, 3.2)

    # Subtle gallery filmstrip thumbnails at bottom (purely visual, no random captions)
    for i, col in enumerate(("#334658", "#4D5F45", "#F2EFE8", "#483C4E", "#3B4A54")):
        tx_t = -212 + i * 90
        rrect(ctx, tx_t, 314, 74, 88, 10)
        ctx.set_source_rgba(*hex_rgba(col, 0.95 if i == 2 else 0.45))
        ctx.fill_preserve()
        if i == 2:
            ctx.set_source_rgba(1, 1, 1, 0.9)
            ctx.set_line_width(3.0)
            ctx.stroke()
        else:
            ctx.new_path()

    ctx.restore()
    ctx.restore()
    _phone_front_fingers(ctx, h_skin, cx=960, cy=548, tilt=0.03, scale=1.02)
    he.draw_vignette(ctx, VW, VH, strength=0.66)


def insert_feet(ctx, T, reveal=1.0, sway=1.0):
    """Balwinder's memory: two sculpted bare feet suspended in the dark doorway above the floor."""
    vgrad(ctx, 0, 0, VW, VH, "#090A10", "#040406")
    # Corridor wall + deep wooden doorway
    rect(ctx, 0, 0, VW, 900, "#121118", 0.0)
    he.draw_wall_texture(ctx, 0, 0, VW, 900, seed=41, alpha=0.09)
    rect(ctx, 0, 882, VW, 18, "#1A1822", 2.5)   # skirting
    rect(ctx, 560, 86, 800, 818, "#2A1C14", 4.0)
    ctx.rectangle(600, 126, 720, 774)
    ctx.set_source_rgba(*hex_rgba("#020204"))
    ctx.fill()

    # Stone threshold & dark floor with subtle wood/tile sheen
    rect(ctx, 0, 900, VW, 180, "#0D0D12", 3.5)
    rect(ctx, 590, 892, 740, 16, "#24222A", 2.5)

    # Cold moonlight inside the dark room
    glow(ctx, 960, 260, 640, "#9FB8FF", 0.22 * reveal)
    s = math.sin(T * 1.4) * 15 * sway

    # Flowing white kurta hem swaying in the darkness
    ctx.move_to(808, 126)
    ctx.line_to(1112, 126)
    ctx.curve_to(1124 + s * 0.3, 360, 1144 + s, 540, 1122 + s, 668)
    ctx.curve_to(1040 + s, 692, 880 + s, 686, 798 + s, 670)
    ctx.curve_to(776 + s, 540, 796 + s * 0.3, 360, 808, 126)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#DFDCD4", reveal))
    ctx.fill_preserve()
    ink(ctx, 3.4, alpha=0.92 * reveal)

    ctx.set_source_rgba(0.10, 0.11, 0.15, 0.24 * reveal)
    ctx.set_line_width(2.4)
    for k in (-104, -28, 56, 118):
        ctx.move_to(960 + k, 146)
        ctx.curve_to(960 + k + s * 0.3, 360, 960 + k + s * 0.8, 540, 960 + k + s, 668)
        ctx.stroke()

    # Two anatomically sculpted bare ankles & dangling pointed feet suspended ~135 px above the threshold
    sr, sg, sb, _ = hex_rgba("#B88262")
    for side, fx in ((-1, -46), (1, 46)):
        ctx.save()
        ctx.translate(960 + fx + s, 666)
        ctx.rotate(s * 0.004)
        ctx.scale(side, 1.0)
        # Tapered shin/ankle + heel + arch + toes pointing slightly downward
        ctx.move_to(-14, 0)
        ctx.line_to(14, 0)
        ctx.curve_to(13, 24, 12, 42, 16, 56)      # front ankle -> instep
        ctx.curve_to(24, 72, 28, 86, 20, 94)      # forefoot -> big toe
        ctx.curve_to(10, 98, -8, 94, -14, 82)     # toe curve -> arch
        ctx.curve_to(-18, 70, -20, 56, -15, 44)   # heel contour
        ctx.curve_to(-13, 28, -14, 14, -14, 0)
        ctx.close_path()
        sh = 0.94 if side < 0 else 1.0
        ctx.set_source_rgba(sr * sh, sg * sh, sb * sh, reveal)
        ctx.fill_preserve()
        ink(ctx, 2.8, alpha=0.92 * reveal)

        # Subtle malleolus ankle bone & toe separation lines
        ctx.set_source_rgba(sr * 0.52, sg * 0.42, sb * 0.38, 0.48 * reveal)
        ctx.set_line_width(1.6)
        ctx.arc(-4, 46, 5, 0.2, 2.5)
        ctx.stroke()
        for tx_o, ty_o in ((12, 86), (4, 88), (-4, 87)):
            ctx.move_to(tx_o, ty_o - 7)
            ctx.line_to(tx_o + 2, ty_o + 4)
            ctx.stroke()
        ctx.restore()

    # Empty dark gap below feet + eerie floor shadow far underneath on threshold
    ellipse(ctx, 960 + s, 912, 142, 13, "#000000", alpha=0.58 * reveal)

    he.draw_floating_particles(ctx, VW, VH, T, count=28, color_hex="#C8D4FF", mode="dust", alpha_scale=0.32)

    # Heavy wooden door leaf ajar on the left
    rect(ctx, 600, 126, 176, 774, "#3A261A", 3.5)
    he._draw_wood_grain(ctx, 600, 126, 176, 774, horizontal=False, alpha=0.22)
    circle(ctx, 754, 520, 9, "#C9A24A", 2.2)

    he.draw_vignette(ctx, VW, VH, strength=0.78)
    if reveal < 0.99:
        ctx.set_source_rgba(0, 0, 0, 1 - reveal)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()


def insert_tap(ctx, T, flow=1.0):
    """Atmospheric dark Indian bathroom cutaway: wall pipe, brass bib-cock tap, washbasin & running water."""
    vgrad(ctx, 0, 0, VW, VH, "#0C1118", "#05070B")

    # Damp glazed bathroom wall tiles with mortar joints & subtle weathering
    rect(ctx, 0, 0, VW, 860, "#101720", 0.0)
    he.draw_wall_texture(ctx, 0, 0, VW, 860, seed=63, alpha=0.09)
    ctx.set_source_rgba(0.45, 0.54, 0.62, 0.13)
    ctx.set_line_width(2.0)
    for x in range(0, VW + 120, 120):
        ctx.move_to(x, 0)
        ctx.line_to(x, 860)
        ctx.stroke()
    for y in range(0, 860, 96):
        ctx.move_to(0, y)
        ctx.line_to(VW, y)
        ctx.stroke()

    # High louvered bathroom ventilator casting cold monsoon moonlight
    rect(ctx, 210, 68, 250, 130, "#0A0E14", 3.2)
    for ly in range(86, 190, 22):
        line(ctx, 222, ly, 448, ly + 6, "#283444", 4.0)
    glow(ctx, 335, 135, 420, "#8EB2E8", 0.14)
    # Diagonal shaft of dim moonlight toward tap
    poly(ctx, [(210, 198), (460, 198), (1260, 860), (760, 860)], "#8EB2E8", lw=0.0, alpha=0.045)

    # Damp mineral stain below pipe joint
    ctx.set_source_rgba(0.05, 0.08, 0.09, 0.42)
    ctx.move_to(915, 370)
    ctx.curve_to(900, 490, 912, 600, 922, 680)
    ctx.curve_to(940, 600, 945, 490, 935, 370)
    ctx.close_path()
    ctx.fill()

    # Bathroom floor
    rect(ctx, 0, 860, VW, 220, "#080B10", 3.5)

    # Exposed galvanized water supply pipe along the tiled wall + clamps
    rect(ctx, 0, 344, 926, 24, "#4A545E", 2.8)
    ctx.set_source_rgba(1, 1, 1, 0.14)
    ctx.rectangle(0, 347, 926, 5)
    ctx.fill()
    for cx_c in (280, 620):
        rect(ctx, cx_c - 8, 338, 16, 36, "#323940", 2.2)

    # Ceramic washbasin + pedestal (sculpted 2D cutout ink)
    # Pedestal column
    poly(ctx, [(930, 816), (1110, 816), (1134, 1080), (906, 1080)], "#8F9AA4", lw=3.6)
    ctx.set_source_rgba(0, 0, 0, 0.22)
    ctx.rectangle(930, 816, 46, 264)
    ctx.fill()

    # Basin outer bowl & rim
    ctx.move_to(650, 676)
    ctx.line_to(1390, 676)
    ctx.curve_to(1396, 714, 1330, 824, 1120, 828)
    ctx.line_to(920, 828)
    ctx.curve_to(710, 824, 644, 714, 650, 676)
    ctx.close_path()
    lg_b = cairo.LinearGradient(650, 676, 1390, 828)
    lg_b.add_color_stop_rgba(0.0, *hex_rgba("#BCC6CF"))
    lg_b.add_color_stop_rgba(0.55, *hex_rgba("#9FAAB4"))
    lg_b.add_color_stop_rgba(1.0, *hex_rgba("#727C86"))
    ctx.set_source(lg_b)
    ctx.fill_preserve()
    ink(ctx, 4.0)

    # Basin top deck lip & dark recessed bowl interior
    rrect(ctx, 640, 660, 760, 32, 14)
    ctx.set_source_rgba(*hex_rgba("#CED7DF"))
    ctx.fill_preserve()
    ink(ctx, 3.4)
    ellipse(ctx, 1020, 694, 320, 26, "#4D5863", 2.6)
    # Pooled water surface inside basin
    ellipse(ctx, 1020, 700, 286, 18, "#6E8EA8", 0.0, alpha=0.45 + 0.20 * flow)

    # Authentic Indian wall Bib-Cock tap (flange + valve body + T-handle + curved nozzle spout)
    # Wall escutcheon flange
    rrect(ctx, 908, 318, 30, 76, 8)
    ctx.set_source_rgba(*hex_rgba("#6E7780"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    # Hex coupling nut
    rect(ctx, 936, 334, 22, 44, "#838D96", 2.6)

    # Curved brass/chrome bib-cock body & downward nozzle
    ctx.move_to(958, 338)
    ctx.line_to(1042, 338)
    ctx.curve_to(1098, 338, 1124, 368, 1126, 424)
    ctx.line_to(1088, 424)
    ctx.curve_to(1086, 390, 1072, 376, 1038, 376)
    ctx.line_to(958, 376)
    ctx.close_path()
    lg_t = cairo.LinearGradient(958, 334, 1126, 424)
    lg_t.add_color_stop_rgba(0.0, *hex_rgba("#B6C0C9"))
    lg_t.add_color_stop_rgba(0.5, *hex_rgba("#8E98A2"))
    lg_t.add_color_stop_rgba(1.0, *hex_rgba("#656E77"))
    ctx.set_source(lg_t)
    ctx.fill_preserve()
    ink(ctx, 3.4)

    # Nozzle lip ring
    rrect(ctx, 1084, 420, 46, 12, 4)
    ctx.set_source_rgba(*hex_rgba("#9BA5AE"))
    ctx.fill_preserve()
    ink(ctx, 2.6)

    # Valve bonnet & classic T-bar cross handle on top
    rect(ctx, 1004, 306, 32, 34, "#7C8690", 2.8)
    rect(ctx, 1014, 282, 12, 26, "#9AA4AE", 2.4)
    rrect(ctx, 976, 270, 88, 16, 7)
    ctx.set_source_rgba(*hex_rgba("#B8C2CB"))
    ctx.fill_preserve()
    ink(ctx, 2.8)
    circle(ctx, 1020, 278, 9, "#838D96", 2.2)
    # Specular metallic highlight on tap neck
    line(ctx, 968, 346, 1054, 346, "#EAF2F8", 2.6, alpha=0.55)

    # Animated running water stream + ripples + splash droplets
    if flow > 0.01:
        wv = 2.6 * math.sin(T * 13.0)
        wv2 = 3.2 * math.cos(T * 17.0)
        sx_c = 1107
        pat = cairo.LinearGradient(sx_c - 16, 432, sx_c + 16, 432)
        pat.add_color_stop_rgba(0.0, 0.68, 0.85, 1.0, 0.22 * flow)
        pat.add_color_stop_rgba(0.45, 0.90, 0.97, 1.0, 0.82 * flow)
        pat.add_color_stop_rgba(0.70, 0.98, 1.00, 1.0, 0.90 * flow)
        pat.add_color_stop_rgba(1.0, 0.68, 0.85, 1.0, 0.24 * flow)
        ctx.set_source(pat)
        ctx.move_to(sx_c - 13, 432)
        ctx.line_to(sx_c + 13, 432)
        ctx.curve_to(sx_c + 11 + wv, 530, sx_c + 9 + wv2, 620, sx_c + 8 + wv, 700)
        ctx.line_to(sx_c - 8 + wv, 700)
        ctx.curve_to(sx_c - 9 + wv2, 620, sx_c - 11 + wv, 530, sx_c - 13, 432)
        ctx.close_path()
        ctx.fill()

        # Shimmering vertical water streaks inside the stream
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.55 * flow)
        ctx.set_line_width(1.8)
        for i in range(4):
            wy = 442 + ((T * 340 + i * 64) % 230)
            ctx.move_to(sx_c - 3 + (i % 2) * 5, wy)
            ctx.line_to(sx_c - 3 + (i % 2) * 5 + wv * 0.4, min(696, wy + 28))
            ctx.stroke()

        # Expanding concentric splash ripples in the basin pool
        for r_i in range(3):
            r_ph = (T * 2.1 + r_i / 3.0) % 1.0
            ctx.save()
            ctx.translate(sx_c + wv, 700)
            ctx.scale(1.0, 0.24)
            ctx.arc(0, 0, 16 + r_ph * 95, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(0.84, 0.94, 1.0, 0.55 * flow * (1.0 - r_ph))
            ctx.set_line_width(2.0)
            ctx.stroke()

        # Fine splash droplets
        for k in range(7):
            ph = (T * 2.8 + k / 7.0) % 1.0
            dx = math.sin(k * 2.3 + 0.5) * 42 * ph
            dy = -34 * math.sin(ph * math.pi)
            ctx.arc(sx_c + dx, 698 + dy, 2.5 + 2.5 * (1 - ph), 0, TAU)
            ctx.set_source_rgba(0.86, 0.95, 1.0, 0.55 * flow * (1 - ph))
            ctx.fill()

    glow(ctx, 1080, 560, 480, "#9FC4FF", 0.11)
    he.draw_vignette(ctx, VW, VH, strength=0.74)


# ----------------------------------------------------------------------------------------------
# Title + chapter cards (Pure Hindi Devanagari)
# ----------------------------------------------------------------------------------------------
def card_title(ctx, T, dur=3.0):
    p = max(0.0, min(1.0, T / dur))
    vgrad(ctx, 0, 0, VW, VH, "#06060A", "#150A0D")
    # Door on the right, slowly creaking open with a cold light slit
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

    # Hindi Devanagari Title Typography (left)
    a1 = he.ease_out(min(1.0, p * 3.0))
    a2 = he.ease_out(max(0.0, min(1.0, (p - 0.18) * 3.0)))
    a3 = he.ease_out(max(0.0, min(1.0, (p - 0.38) * 3.0)))
    text(ctx, "खुला", 156, 415, 196, "#E63946", alpha=a1, align="left", outline=14)
    text(ctx, "दरवाज़ा", 156, 635, 196, "#F1EBDD", alpha=a2, align="left", outline=14)
    rect(ctx, 158, 696, 520 * a3, 10, "#E63946", 0.0, alpha=a3)
    text(ctx, "भाग १", 158, 792, 72, "#F1EBDD", alpha=a3, align="left", outline=6)
    draw_rain(ctx, VW, VH, T, intensity=0.8, alpha=0.16, seed=31)
    he.draw_vignette(ctx, VW, VH, strength=0.70)


def card_chapter(ctx, progress, prev_label, teaser, next_title, T=0.0):
    he.draw_radial_spotlight(ctx, VW, VH, VW / 2, VH / 2, inner_hex="#3A0C10", outer_hex="#070507", radius=860)
    # Door motif: a tall door ajar, breathing open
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

    # Hindi Devanagari Chapter Card Typography
    a1 = he.ease_out(min(1.0, progress * 3.0))
    text(ctx, prev_label, 960, 295, 44, "#C9B8B8", alpha=a1 * 0.88, outline=4)
    if progress > 0.18:
        a2 = he.ease_out(min(1.0, (progress - 0.18) * 3.2))
        text(ctx, teaser, 960, 420, 62, "#F5F5F5", alpha=a2, outline=6)
    if progress > 0.42:
        a3 = he.ease_out(min(1.0, (progress - 0.42) * 3.2))
        text(ctx, next_title, 960, 608 + (1 - a3) * 18, 124, "#E63946", alpha=a3, outline=12)
        rect(ctx, 960 - 420 * a3, 654, 840 * a3, 5, "#E63946", 0.0, alpha=0.85 * a3)
    he.draw_vignette(ctx, VW, VH, strength=0.74)
    fade = 1.0 - he.ease_out(min(1.0, progress * 7.0))
    fade = max(fade, he.ease_in_out(max(0.0, (progress - 0.93) / 0.07)))
    if fade > 0.01:
        ctx.set_source_rgba(0, 0, 0, fade)
        ctx.rectangle(0, 0, VW, VH)
        ctx.fill()
