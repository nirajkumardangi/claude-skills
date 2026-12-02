"""Stage sets for KHULA DARWAZA (Part 1). Every set is a 2800x1080 stage drawn in stage space."""
import math

import horror_engine as he
from horror_engine import cairo, hex_rgba

from common import (TAU, ink, rect, poly, circle, ellipse, line, glow, vgrad, text,
                    draw_rain, draw_rain_splashes, draw_tube_light, draw_door, draw_hanging_cloth,
                    draw_stool)

W, H = 2800, 1080

# ----------------------------------------------------------------------------------------------
# STREET - rainy night outside "Shanti Niwas"
# ----------------------------------------------------------------------------------------------
BLD_X0, BLD_X1, BLD_Y0 = 330, 1950, 30
FLOOR_H = 205
WALL_Y = 600
GATE_X0, GATE_X1 = 1150, 1500


def win_rect(f, c):
    """Window rectangle of floor f (0 = top / third floor) and column c."""
    return (430 + c * 250, BLD_Y0 + 30 + f * FLOOR_H, 140, 120)


def flat304_window():
    return win_rect(0, 3)


def street(ctx, t, w=W, h=H, rain=1.0, lamp=1.0, win304=0.0, gate=0.55, tv=1.0):
    # sky
    pat = cairo.LinearGradient(0, 0, 0, 800)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#050810"))
    pat.add_color_stop_rgba(0.6, *hex_rgba("#0F182C"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#1A2640"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, 800)
    ctx.fill()
    # slow storm clouds
    for i in range(6):
        cx = (i * 520 + t * 14) % (w + 600) - 300
        ellipse(ctx, cx, 70 + (i % 3) * 46, 330, 64, "#0B1222", alpha=0.55)
    # far skyline
    for i in range(10):
        bx = i * 310 - 80
        bh = 120 + ((i * 53) % 150)
        rect(ctx, bx, 640 - bh, 250, bh + 60, "#090E1C", 0.0)
        for k in range(3):
            if (i * 7 + k * 3) % 5 == 0:
                rect(ctx, bx + 30 + k * 70, 640 - bh + 30 + k * 22, 22, 26, "#6E5A2E", 0.0, alpha=0.5)

    # --- Shanti Niwas building
    vgrad(ctx, BLD_X0, BLD_Y0, BLD_X1 - BLD_X0, 800 - BLD_Y0, "#2B2D3A", "#22232E")
    he.draw_wall_texture(ctx, BLD_X0, BLD_Y0, BLD_X1 - BLD_X0, 800 - BLD_Y0, seed=71, alpha=0.07)
    rect(ctx, BLD_X0, BLD_Y0, BLD_X1 - BLD_X0, 800 - BLD_Y0, "#000000", 0.0, alpha=0.0)
    ctx.rectangle(BLD_X0, BLD_Y0, BLD_X1 - BLD_X0, 800 - BLD_Y0)
    ink(ctx, 4.0)
    rect(ctx, BLD_X0 - 18, BLD_Y0 - 24, BLD_X1 - BLD_X0 + 36, 28, "#3A3C4A", 3.5)
    # water tank on the roof
    for lx in (1660, 1760):
        line(ctx, lx, BLD_Y0 - 24, lx, BLD_Y0 - 70, "#15161D", 6.0)
    rect(ctx, 1640, BLD_Y0 - 150, 150, 82, "#12131A", 3.0)
    # floor bands
    for f in range(1, 3):
        line(ctx, BLD_X0, BLD_Y0 + f * FLOOR_H, BLD_X1, BLD_Y0 + f * FLOOR_H, "#1A1B24", 5.0)
    # windows
    lit = {(0, 1): ("#F2C14E", 0.50), (1, 4): ("#7FB6FF", 0.34 * tv), (1, 0): ("#F2C14E", 0.28)}
    for f in range(3):
        for c in range(6):
            wx, wy, ww, wh = win_rect(f, c)
            rect(ctx, wx - 9, wy - 9, ww + 18, wh + 18, "#15161E", 3.0)
            col, a = lit.get((f, c), ("#0A0F1F", 1.0))
            rect(ctx, wx, wy, ww, wh, col, 0.0, alpha=a)
            if (f, c) in lit:
                glow(ctx, wx + ww / 2, wy + wh / 2, 190, col, a * 0.55)
            line(ctx, wx + ww / 2, wy, wx + ww / 2, wy + wh, "#15161E", 4.0)
            rect(ctx, wx - 20, wy + wh + 8, ww + 40, 12, "#3A3C4A", 2.5)
    # flat 304 window (top floor, 4th column): pale flicker when something is inside
    if win304 > 0.01:
        wx, wy, ww, wh = flat304_window()
        flick = 0.75 + 0.25 * math.sin(t * 23.0) * math.sin(t * 5.1)
        rect(ctx, wx, wy, ww, wh, "#CFE0FF", 0.0, alpha=min(1.0, win304 * flick))
        glow(ctx, wx + ww / 2, wy + wh / 2, 260, "#CFE0FF", 0.5 * win304 * flick)

    # --- compound wall
    rect(ctx, 0, WALL_Y, w, 200, "#322E3A", 4.0)
    he.draw_wall_texture(ctx, 0, WALL_Y, w, 200, seed=83, alpha=0.09)
    rect(ctx, 0, WALL_Y - 14, w, 20, "#443F4C", 3.0)
    # damp streaks
    for i in range(14):
        sx = 60 + i * 205
        vgrad(ctx, sx, WALL_Y + 6, 26 + (i % 3) * 10, 120 + (i % 4) * 22, "#1D1A24", "#322E3A", alpha=0.55)

    # --- gate with Hindi name board
    rect(ctx, GATE_X0 - 46, 470, 46, 330, "#4A4452", 3.5)
    rect(ctx, GATE_X1, 470, 46, 330, "#4A4452", 3.5)
    rect(ctx, GATE_X0 - 60, 440, GATE_X1 - GATE_X0 + 120, 112, "#D8C7A0", 4.0)
    rect(ctx, GATE_X0 - 48, 452, GATE_X1 - GATE_X0 + 96, 88, "#C9B68C", 2.0)
    text(ctx, "शांति निवास", (GATE_X0 + GATE_X1) / 2, 513, 52, "#5A1E1E")
    # lobby seen through the gate
    rect(ctx, GATE_X0, 560, GATE_X1 - GATE_X0, 240, "#0B0C11", 0.0)
    glow(ctx, (GATE_X0 + GATE_X1) / 2, 640, 150, "#F2C14E", 0.20)
    # iron gate leaves (swing inward -> get narrower)
    lw_ = 175 * (1.0 - 0.72 * gate)
    for side in (-1, 1):
        gx = GATE_X0 if side < 0 else GATE_X1 - lw_
        rect(ctx, gx, 566, lw_, 232, "#15161C", 3.0, alpha=0.35)
        for k in range(6):
            bx = gx + 8 + k * (lw_ - 16) / 5.0
            line(ctx, bx, 572, bx, 792, "#15161C", 5.0)
        line(ctx, gx, 660, gx + lw_, 660, "#15161C", 5.0)

    # --- guard cabin + stool
    rect(ctx, 1620, 596, 236, 204, "#2B2A33", 3.5)
    poly(ctx, [(1596, 600), (1880, 600), (1850, 556), (1626, 556)], "#3A3C4A", 3.2)
    rect(ctx, 1652, 646, 150, 88, "#6E5A2E", 3.0, alpha=0.75)
    glow(ctx, 1727, 690, 150, "#F2C14E", 0.20)
    rect(ctx, 1668, 604, 118, 30, "#D8C7A0", 2.0)
    text(ctx, "सुरक्षा", 1727, 627, 22, "#2A1A10")
    draw_stool(ctx, 1930, 812, 96, 118)

    # --- pavement + road
    rect(ctx, 0, 800, w, 52, "#2B2C33", 3.0)
    rect(ctx, 0, 852, w, h - 852, "#000000", 0.0, alpha=0.0)
    pat = cairo.LinearGradient(0, 852, 0, h)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#1A1C22"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#0C0E12"))
    ctx.set_source(pat)
    ctx.rectangle(0, 852, w, h - 852)
    ctx.fill()
    line(ctx, 0, 852, w, 852, "#45464F", 4.0)
    for i in range(8):
        rect(ctx, 120 + i * 360, 968, 170, 10, "#5A5B45", 0.0, alpha=0.45)

    # --- street lamp with rain cone
    line(ctx, 2330, 800, 2330, 300, "#1B1C22", 12.0)
    line(ctx, 2330, 304, 2226, 290, "#1B1C22", 9.0)
    poly(ctx, [(2196, 286), (2252, 280), (2258, 304), (2190, 308)], "#2A2B33", 3.0)
    if lamp > 0.01:
        pat = cairo.LinearGradient(0, 300, 0, 1010)
        pat.add_color_stop_rgba(0.0, 1.0, 0.86, 0.55, 0.30 * lamp)
        pat.add_color_stop_rgba(1.0, 1.0, 0.86, 0.55, 0.02 * lamp)
        ctx.set_source(pat)
        ctx.move_to(2206, 306)
        ctx.line_to(2240, 306)
        ctx.line_to(2560, 1010)
        ctx.line_to(1880, 1010)
        ctx.close_path()
        ctx.fill()
        glow(ctx, 2224, 306, 120, "#FFE3A0", 0.75 * lamp)
        ellipse(ctx, 2224, 1010, 330, 34, "#FFE3A0", alpha=0.10 * lamp)
    # wet reflections
    for rx, col, a in ((2224, "#FFE3A0", 0.20), (1727, "#F2C14E", 0.10), (1325, "#F2C14E", 0.08)):
        vgrad(ctx, rx - 46, 856, 92, 210, col, col, alpha=a * lamp)

    # --- tree behind the wall (left)
    sway = math.sin(t * 1.3) * 9.0
    rect(ctx, 96, 330, 54, 280, "#0C0F16", 0.0)
    for ox, oy, r in [(70, 250, 120), (190, 210, 136), (290, 270, 104), (150, 150, 110)]:
        circle(ctx, ox + sway, oy, r, "#0A0E15", 0.0)


def street_front(ctx, t, w=W, h=H, rain=1.0, **_):
    if rain > 0.01:
        draw_rain(ctx, w, h, t, intensity=rain)
        draw_rain_splashes(ctx, 0, w, 862, 1070, t, count=int(54 * rain))


# ----------------------------------------------------------------------------------------------
# STAIRWELL - wet stairs up to the third floor
# ----------------------------------------------------------------------------------------------
STAIR_X0, STAIR_Y0, STEP_W, STEP_H, N_STEPS = 250, 990, 225, 45, 8
LAND_Y = STAIR_Y0 - N_STEPS * STEP_H          # 630
STAIR_X1 = STAIR_X0 + STEP_W * N_STEPS        # 2050


def stair_y(x):
    """Foot height of the staircase at stage x (smooth ramp used for walking)."""
    if x <= STAIR_X0:
        return float(STAIR_Y0)
    if x >= STAIR_X1:
        return float(LAND_Y)
    return STAIR_Y0 - (x - STAIR_X0) * (STEP_H / float(STEP_W))


def stairwell(ctx, t, w=W, h=H, wet=1.0, bulb=1.0, number="3"):
    vgrad(ctx, 0, 0, w, 470, "#2B3638", "#263132")
    vgrad(ctx, 0, 470, w, h - 470, "#1C2729", "#161F21")
    he.draw_wall_texture(ctx, 0, 0, w, h, seed=91, alpha=0.08)
    line(ctx, 0, 470, w, 470, "#12191A", 6.0)
    # window with rain
    he.draw_night_window(ctx, 560, 250, 300, 300, t, red_eyes_alpha=0.0)
    ctx.save()
    ctx.rectangle(410, 100, 300, 300)
    ctx.clip()
    draw_rain(ctx, 900, 500, t, intensity=0.6, seed=7)
    ctx.restore()
    # Hindi floor stencil painted on the landing wall (with standard 0-9 numerals)
    if number:
        num_str = str(number).translate(str.maketrans("०१२३४५६७८९", "0123456789"))
        text(ctx, num_str, 2440, 355, 176, "#B9B49C", alpha=0.62)
        line(ctx, 2330, 392, 2550, 392, "#B9B49C", 7.0, alpha=0.6)
        text(ctx, "फ़्लैट 301 – 304", 2440, 444, 32, "#B9B49C", alpha=0.58)
    # hanging bulb
    line(ctx, 1500, 0, 1500, 118, "#0A0A0A", 4.0)
    fl = bulb * (0.93 + 0.07 * math.sin(t * 17.0))
    circle(ctx, 1500, 136, 18, "#FFE3A0", 3.0, alpha=0.35 + 0.65 * fl)
    glow(ctx, 1500, 150, 760, "#FFCF80", 0.30 * fl)

    # --- stairs
    pts = [(0, STAIR_Y0), (STAIR_X0, STAIR_Y0)]
    for i in range(N_STEPS):
        x = STAIR_X0 + i * STEP_W
        y = STAIR_Y0 - (i + 1) * STEP_H
        pts.append((x, y))
        pts.append((x + STEP_W, y))
    pts += [(w, LAND_Y), (w, h), (0, h)]
    poly(ctx, pts, "#3A3E46", 4.0)
    for i in range(N_STEPS):
        x = STAIR_X0 + i * STEP_W
        y = STAIR_Y0 - (i + 1) * STEP_H
        rect(ctx, x, y - 2, STEP_W, 12, "#69707B", 2.0)
        line(ctx, x, y + 12, x, y + STEP_H, "#14161A", 7.0)
        if wet > 0.01:
            ellipse(ctx, x + 96 + (i % 3) * 26, y + 3, 62, 6, "#7C9CC0", alpha=0.34 * wet)
            ellipse(ctx, x + 80 + (i % 3) * 26, y + 2, 22, 2.4, "#DCEBFF", alpha=0.50 * wet)
    rect(ctx, STAIR_X1, LAND_Y - 2, w - STAIR_X1, 12, "#69707B", 2.0)
    if wet > 0.01:
        ellipse(ctx, 2380, LAND_Y + 3, 110, 7, "#7C9CC0", alpha=0.30 * wet)
    # under-stair shadow
    poly(ctx, [(STAIR_X0 + 120, STAIR_Y0 + 40), (STAIR_X1, LAND_Y + 40), (STAIR_X1, h), (STAIR_X0 + 120, h)],
         "#15171A", 0.0, alpha=0.72)
    # railing
    for bx in range(STAIR_X0 + 40, STAIR_X1, 150):
        line(ctx, bx, stair_y(bx) - 2, bx, stair_y(bx) - 196, "#101214", 6.0)
    line(ctx, STAIR_X0, STAIR_Y0 - 196, STAIR_X1, LAND_Y - 196, "#101214", 10.0)
    for bx in range(STAIR_X1 + 60, w, 150):
        line(ctx, bx, LAND_Y - 2, bx, LAND_Y - 196, "#101214", 6.0)
    line(ctx, STAIR_X1, LAND_Y - 196, w, LAND_Y - 196, "#101214", 10.0)
    # potted plant on the landing
    rect(ctx, 2660, LAND_Y - 74, 76, 74, "#7A4630", 3.0)
    for lx, ly in ((2676, LAND_Y - 96), (2700, LAND_Y - 118), (2724, LAND_Y - 94)):
        circle(ctx, lx, ly, 28, "#234229", 2.5)


# ----------------------------------------------------------------------------------------------
# CORRIDOR - third floor, doors 302 and 304
# ----------------------------------------------------------------------------------------------
DOOR304 = (1480, 190, 280, 580)       # x, y, w, h
DOOR302 = (520, 190, 280, 580)
FLOOR_CORR = 770


def corridor(ctx, t, w=W, h=H, door_open=0.22, light=1.0, flicker=0.25, peek=0.0, cloth_sway=1.0,
             interior_light=0.0, door302_open=0.0, cloth=1.0, figure=0.0, diya=0.0):
    vgrad(ctx, 0, 0, w, FLOOR_CORR, "#2A2933", "#1F1E27")
    he.draw_wall_texture(ctx, 0, 0, w, FLOOR_CORR, seed=57, alpha=0.08)
    # dado band
    rect(ctx, 0, 560, w, FLOOR_CORR - 560, "#1A1921", 0.0, alpha=0.55)
    line(ctx, 0, 560, w, 560, "#121118", 4.0)
    # floor
    pat = cairo.LinearGradient(0, FLOOR_CORR, 0, h)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#1B191F"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#0E0D11"))
    ctx.set_source(pat)
    ctx.rectangle(0, FLOOR_CORR, w, h - FLOOR_CORR)
    ctx.fill()
    he._draw_floor_seam(ctx, w, FLOOR_CORR)
    ctx.set_source_rgba(0.05, 0.05, 0.06, 0.5)
    ctx.set_line_width(2.0)
    for fx in range(0, w + 300, 300):
        ctx.move_to(fx, FLOOR_CORR)
        ctx.line_to(fx - 120, h)
        ctx.stroke()

    # tube light
    draw_tube_light(ctx, 1060, 46, t, length=320, on=light, flicker=flicker)

    # window at the far end with rain
    he.draw_night_window(ctx, 2480, 330, 300, 300, t, red_eyes_alpha=0.0)
    ctx.save()
    ctx.rectangle(2330, 180, 300, 300)
    ctx.clip()
    draw_rain(ctx, 2700, 560, t, intensity=0.6, seed=11)
    ctx.restore()

    # wall calendar
    rect(ctx, 1120, 300, 110, 150, "#E9E2CF", 3.0)
    rect(ctx, 1120, 300, 110, 40, "#B23A2E", 0.0)
    for r in range(3):
        for c in range(4):
            rect(ctx, 1134 + c * 22, 356 + r * 26, 14, 14, "#8E8776", 0.0, alpha=0.8)

    # door 302 (closed)
    draw_door(ctx, *DOOR302, open_=door302_open, number="302", hinge="left", color="#4E3324")

    # door 304 (ajar) with whatever is visible inside
    x, y, dw, dh = DOOR304
    rect(ctx, x - 16, y - 16, dw + 32, dh + 16, "#33241B", 3.5)
    ctx.rectangle(x, y, dw, dh)
    ctx.set_source_rgba(*hex_rgba("#040405"))
    ctx.fill()
    if peek > 0.01:
        ctx.save()
        ctx.rectangle(x, y, dw, dh)
        ctx.clip()
        # miniature of the flat interior seen through the gap
        vgrad(ctx, x, y, dw, dh, "#131218", "#0B0A0E")
        ctx.rectangle(x, y + dh * 0.80, dw, dh * 0.20)
        ctx.set_source_rgba(*hex_rgba("#0E0C10"))
        ctx.fill()
        if interior_light > 0.01:
            glow(ctx, x + dw * 0.35, y + dh * 0.86, 260, "#FFB347", 0.55 * interior_light)
        # closed window: there is no wind inside
        rect(ctx, x + dw * 0.60, y + 170, 84, 120, "#0A1020", 2.5)
        line(ctx, x + dw * 0.60 + 42, y + 170, x + dw * 0.60 + 42, y + 290, "#1A1D26", 3.0)
        if cloth > 0.01:
            draw_hanging_cloth(ctx, x + dw * 0.36, y + 110, t, w=190, h=330, sway=cloth_sway,
                               color="#D9D6CF", alpha=min(1.0, peek) * cloth)
        if figure > 0.01:
            # Sculpted woman-shaped shadow standing just inside the dark doorway
            fx_, fy_ = x + dw * 0.30, y + dh * 0.86
            sway = math.sin(t * 0.9) * 2.5
            # Flowing dark hair + head + neck + kurta silhouette
            ellipse(ctx, fx_ + sway, fy_ - 324, 30, 38, "#0F1016", alpha=figure)
            ctx.move_to(fx_ - 28 + sway, fy_ - 320)
            ctx.curve_to(fx_ - 42 + sway, fy_ - 255, fx_ - 36 + sway, fy_ - 190, fx_ - 26 + sway, fy_ - 160)
            ctx.line_to(fx_ + 24 + sway, fy_ - 160)
            ctx.curve_to(fx_ + 34 + sway, fy_ - 195, fx_ + 36 + sway, fy_ - 255, fx_ + 26 + sway, fy_ - 320)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba("#0C0D12", figure))
            ctx.fill()
            ctx.move_to(fx_ - 46 + sway, fy_)
            ctx.curve_to(fx_ - 44 + sway, fy_ - 170, fx_ - 38 + sway, fy_ - 270, fx_ - 12 + sway, fy_ - 286)
            ctx.line_to(fx_ + 12 + sway, fy_ - 286)
            ctx.curve_to(fx_ + 38 + sway, fy_ - 270, fx_ + 44 + sway, fy_ - 170, fx_ + 46 + sway, fy_)
            ctx.close_path()
            ctx.set_source_rgba(*hex_rgba("#16171E", figure))
            ctx.fill()
        if diya > 0.01:
            he.draw_flickering_diya(ctx, x + dw * 0.22, y + dh * 0.93, t, scale=0.55, ink_outline=True)
            glow(ctx, x + dw * 0.22, y + dh * 0.90, 260, "#FFB347", 0.5 * diya)
        ctx.restore()
    leaf_w = dw * (1.0 - 0.80 * door_open)
    lx = x + dw - leaf_w
    rect(ctx, lx, y, leaf_w, dh, "#5A3A26", 3.2)
    he._draw_wood_grain(ctx, lx, y, leaf_w, dh, horizontal=False, alpha=0.20)
    for py, ph in ((y + 40, dh * 0.34), (y + dh * 0.48, dh * 0.40)):
        rect(ctx, lx + leaf_w * 0.14, py, leaf_w * 0.72, ph, "#4C3020", 2.2, alpha=0.9)
    circle(ctx, lx + 22, y + dh * 0.52, 9, "#C9A24A", 2.2)
    if leaf_w > 70:
        rect(ctx, lx + leaf_w * 0.5 - 44, y + 86, 88, 46, "#C9A24A", 2.4)
        text(ctx, "304", lx + leaf_w * 0.5, y + 121, 34, "#2A1A10")
    # doormat
    poly(ctx, [(1470, 806), (1770, 806), (1800, 852), (1440, 852)], "#4A3A2A", 3.0)
    # potted plant
    rect(ctx, 2150, FLOOR_CORR - 70, 84, 70, "#7A4630", 3.0)
    for lx_, ly_ in ((2168, FLOOR_CORR - 96), (2192, FLOOR_CORR - 122), (2218, FLOOR_CORR - 94)):
        circle(ctx, lx_, ly_, 30, "#234229", 2.5)


def corridor_front(ctx, t, w=W, h=H, rain=0.0, **_):
    if rain > 0.01:
        draw_rain(ctx, w, h, t, intensity=rain, alpha=0.16, seed=5)


# ----------------------------------------------------------------------------------------------
# FLAT 304 - the room inside
# ----------------------------------------------------------------------------------------------
FLOOR_FLAT = 800


def flat304(ctx, t, w=W, h=H, mode="dark", cloth=1.0, cloth_sway=1.0, diya=0.0, box=0.0, box_open=0.0,
            speaker=0.0, mattress=1.0, moon=1.0, box_x=1130, diya_x=1480):
    dark = mode in ("dark", "peek")
    top, bot = ("#161620", "#0C0C12") if dark else ("#231F23", "#161317")
    vgrad(ctx, 0, 0, w, FLOOR_FLAT, top, bot)
    he.draw_wall_texture(ctx, 0, 0, w, FLOOR_FLAT, seed=63, alpha=0.09 if dark else 0.11)

    # Subtle lower plaster dado band + skirting board across entire room
    rect(ctx, 0, 560, w, FLOOR_FLAT - 560, "#101017" if dark else "#1B171B", 0.0, alpha=0.65)
    line(ctx, 0, 560, w, 560, "#0A0A10", 3.5)
    rect(ctx, 0, FLOOR_FLAT - 18, w, 18, "#1F1B22" if dark else "#2B2326", 2.5)

    # Monsoon damp patch + fine plaster cracks on upper wall so left/mid framing has rich depth
    ellipse(ctx, 640, 210, 145, 78, "#0A0B10", alpha=0.36)
    ctx.set_source_rgba(0.04, 0.04, 0.06, 0.55)
    ctx.set_line_width(2.0)
    for pts_c in (
        [(610, 150), (636, 204), (622, 248), (648, 286)],
        [(636, 204), (674, 224)],
        [(1690, 90), (1706, 142), (1694, 186)],
    ):
        ctx.move_to(*pts_c[0])
        for px_c, py_c in pts_c[1:]:
            ctx.line_to(px_c, py_c)
        ctx.stroke()

    # Left entrance door frame & narrow corridor light slit (spatial anchor on left)
    rect(ctx, 44, 150, 154, FLOOR_FLAT - 150, "#231812", 3.5)
    rect(ctx, 62, 168, 120, FLOOR_FLAT - 168, "#2F2018", 2.8)
    he._draw_wood_grain(ctx, 62, 168, 120, FLOOR_FLAT - 168, horizontal=False, alpha=0.18)
    circle(ctx, 164, 490, 7, "#9E8240", 2.0)
    # Conduit pipe + vintage Indian wall switchboard (unlit)
    line(ctx, 412, 0, 412, 418, "#23242E", 5.0)
    rect(ctx, 386, 416, 54, 72, "#9A9488" if not dark else "#56545C", 2.6)
    for sy_b in (432, 452, 470):
        rect(ctx, 404, sy_b, 18, 8, "#2B2A30", 1.5)

    # Motionless 3-blade ceiling fan ("हवा बंद थी" — visual proof that the air inside is completely still)
    fx_fan = 1815
    poly(ctx, [(fx_fan - 20, 0), (fx_fan + 20, 0), (fx_fan + 12, 16), (fx_fan - 12, 16)],
         "#262834" if dark else "#4E4740", 2.4)
    line(ctx, fx_fan, 16, fx_fan, 148, "#222430" if dark else "#453F3A", 7.0)
    poly(ctx, [(fx_fan - 34, 152), (fx_fan - 205, 160), (fx_fan - 198, 174), (fx_fan - 34, 162)],
         "#2B2E3B" if dark else "#5E5449", 2.6)
    poly(ctx, [(fx_fan + 34, 152), (fx_fan + 205, 160), (fx_fan + 198, 174), (fx_fan + 34, 162)],
         "#2B2E3B" if dark else "#5E5449", 2.6)
    poly(ctx, [(fx_fan - 14, 162), (fx_fan + 14, 162), (fx_fan + 24, 200), (fx_fan - 24, 200)],
         "#21232E" if dark else "#4F463D", 2.4)
    ellipse(ctx, fx_fan, 156, 38, 13, "#343846" if dark else "#6C6155", 2.8)

    # Empty nail + faded rectangular frame ghost mark on the wall (signs of someone hiding)
    rect(ctx, 680, 260, 130, 162, "#0B0B11", 0.0, alpha=0.32)
    circle(ctx, 745, 252, 4, "#3A3A44", 1.5)

    # Tiled apartment floor with perspective seams
    pat = cairo.LinearGradient(0, FLOOR_FLAT, 0, h)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#15131A" if dark else "#211B1A"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#08070B" if dark else "#100D0D"))
    ctx.set_source(pat)
    ctx.rectangle(0, FLOOR_FLAT, w, h - FLOOR_FLAT)
    ctx.fill()
    he._draw_floor_seam(ctx, w, FLOOR_FLAT)
    ctx.set_source_rgba(0.04, 0.04, 0.06, 0.45)
    ctx.set_line_width(2.0)
    for fx in range(160, w + 280, 280):
        ctx.move_to(fx, FLOOR_FLAT)
        ctx.line_to(fx - 130, h)
        ctx.stroke()

    # Closed rainy window + cold diagonal moonlight shaft
    he.draw_night_window(ctx, 2240, 300, 360, 340, t, red_eyes_alpha=0.0)
    ctx.save()
    ctx.rectangle(2060, 130, 360, 340)
    ctx.clip()
    draw_rain(ctx, 2500, 600, t, intensity=0.55, seed=13)
    ctx.restore()
    if moon > 0.01:
        mpat = cairo.LinearGradient(2240, 300, 1360, 1020)
        mpat.add_color_stop_rgba(0.0, 0.68, 0.80, 1.0, 0.22 * moon)
        mpat.add_color_stop_rgba(1.0, 0.68, 0.80, 1.0, 0.0)
        ctx.set_source(mpat)
        ctx.move_to(2065, 470)
        ctx.line_to(2415, 470)
        ctx.line_to(1880, 1080)
        ctx.line_to(1160, 1080)
        ctx.close_path()
        ctx.fill()

    # Clothesline wall hooks + swaying white cloth
    if cloth > 0.01:
        for hx in (1110, 1690):
            circle(ctx, hx, 138, 7, "#2A2A32", 2.0)
        draw_hanging_cloth(ctx, 1400, 152, t, w=260, h=440, sway=cloth_sway,
                           color="#C8C5BE" if dark else "#E9E6DF", alpha=cloth)

    # Wooden side table + portable speaker playing the crying loop
    rect(ctx, 1880, 640, 220, 160, "#3C2416", 3.5)
    he._draw_wood_grain(ctx, 1880, 640, 220, 160, horizontal=True)
    rect(ctx, 1866, 626, 248, 20, "#4E301D", 3.0)
    if speaker > 0.01:
        rect(ctx, 1926, 558, 118, 68, "#262A30", 3.0)
        circle(ctx, 1964, 592, 21, "#14161A", 2.4)
        circle(ctx, 1964, 592, 8, "#2C3038", 1.6)
        for k in range(3):
            line(ctx, 1998, 576 + k * 15, 2030, 576 + k * 15, "#6B7078", 3.0)
        blink = 0.5 + 0.5 * math.sin(t * 6.0)
        circle(ctx, 2030, 566, 4.5, "#E63946", 0.0, alpha=speaker * blink)
        if speaker > 0.5:
            for k in range(3):
                ph = (t * 0.9 + k / 3.0) % 1.0
                ctx.arc(1964, 592, 26 + ph * 70, -0.7, 0.7)
                ctx.set_source_rgba(0.9, 0.9, 0.95, 0.30 * (1 - ph) * speaker)
                ctx.set_line_width(3.0)
                ctx.stroke()

    # Quilted floor mattress (gadda), bolster pillow, rumpled sheet & steel tumbler
    if mattress > 0.01:
        # Quilted cotton mattress with rounded profile
        ctx.move_to(256, 744)
        ctx.line_to(864, 744)
        ctx.curve_to(886, 744, 890, 804, 866, 804)
        ctx.line_to(254, 804)
        ctx.curve_to(232, 804, 234, 744, 256, 744)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#484256", mattress))
        ctx.fill_preserve()
        ink(ctx, 3.2, alpha=0.92 * mattress)
        # Quilting tufts
        for qx in range(320, 820, 110):
            line(ctx, qx, 766, qx + 18, 766, "#2E2938", 2.4, alpha=0.7 * mattress)
        # Plump pillow with crease
        ctx.move_to(276, 712)
        ctx.curve_to(325, 698, 415, 698, 458, 714)
        ctx.curve_to(472, 728, 466, 748, 446, 748)
        ctx.line_to(282, 748)
        ctx.curve_to(262, 748, 260, 724, 276, 712)
        ctx.close_path()
        ctx.set_source_rgba(*hex_rgba("#B6AFA2" if not dark else "#8D887E", mattress))
        ctx.fill_preserve()
        ink(ctx, 2.8, alpha=0.9 * mattress)
        # Draped chaddar blanket
        poly(ctx, [(510, 742), (856, 742), (878, 804), (488, 804)], "#5E383C", 2.8, alpha=mattress)
        # Stainless-steel water tumbler (gilas) + plate at head of mattress
        ellipse(ctx, 206, 804, 30, 7, "#6E7680", 2.0, alpha=mattress)
        poly(ctx, [(190, 756), (222, 756), (218, 802), (194, 802)], "#9AA3AD", 2.4, alpha=mattress)
        line(ctx, 198, 762, 200, 796, "#DCE6F0", 2.0, alpha=0.45 * mattress)

    # Subtle dust motes in the room air
    he.draw_floating_particles(ctx, w, FLOOR_FLAT, t, count=22, color_hex="#B8C8E8", mode="dust", alpha_scale=0.22)

    # Iron document box
    if box > 0.01:
        from common import draw_iron_box
        draw_iron_box(ctx, box_x, FLOOR_FLAT + 46, scale=1.15, open_=box_open)

    # Flickering clay diya on the floor
    if diya > 0.01:
        he.draw_flickering_diya(ctx, diya_x, FLOOR_FLAT + 52, t, scale=0.95, ink_outline=True)
        glow(ctx, diya_x, FLOOR_FLAT + 20, 900, "#FFB347", 0.34 * diya)
        ellipse(ctx, diya_x, FLOOR_FLAT + 60, 420, 46, "#FFB347", alpha=0.10 * diya)


def flat304_front(ctx, t, w=W, h=H, darkness=0.0, **_):
    if darkness > 0.01:
        ctx.set_source_rgba(0.0, 0.0, 0.02, darkness)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()


# ----------------------------------------------------------------------------------------------
# GATE (day) - Shanti Niwas gate, guard's charpai
# ----------------------------------------------------------------------------------------------
def gate_day(ctx, t, w=W, h=H, sign=True):
    he.draw_indian_courtyard(ctx, w, h, t, night=False)
    # Hindi name board on the compound wall
    if sign:
        rect(ctx, 700, 262, 380, 84, "#D8C7A0", 4.0)
        rect(ctx, 712, 272, 356, 64, "#C9B68C", 2.0)
        text(ctx, "शांति निवास", 890, 319, 42, "#5A1E1E")
        for px in (740, 1040):
            rect(ctx, px - 8, 346, 16, 22, "#4D4037", 2.5)
    # iron gate in the wall
    rect(ctx, 700, 372, 380, 348, "#1E1A18", 0.0, alpha=0.55)
    for k in range(11):
        bx = 712 + k * 35.6
        line(ctx, bx, 378, bx, 716, "#16181C", 6.0)
    line(ctx, 700, 520, 1080, 520, "#16181C", 6.0)
    # guard kiosk
    rect(ctx, 2440, 430, 270, 290, "#8E7A69", 3.5)
    poly(ctx, [(2414, 434), (2736, 434), (2700, 384), (2450, 384)], "#6B5E52", 3.2)
    rect(ctx, 2480, 500, 150, 100, "#3A322C", 3.0)
    rect(ctx, 2470, 442, 170, 34, "#D8C7A0", 2.0)
    text(ctx, "सुरक्षा", 2555, 468, 24, "#2A1A10")
    # tea flask + glass on the charpai
    rect(ctx, 2232, 632, 30, 50, "#8A8F96", 2.5)
    rect(ctx, 2236, 620, 22, 14, "#5A3A26", 2.0)


# ----------------------------------------------------------------------------------------------
# TEA STALL (dusk)
# ----------------------------------------------------------------------------------------------
FLOOR_STALL = 810


def teastall(ctx, t, w=W, h=H, bulb=1.0):
    pat = cairo.LinearGradient(0, 0, 0, 640)
    pat.add_color_stop_rgba(0.0, *hex_rgba("#231B3A"))
    pat.add_color_stop_rgba(0.55, *hex_rgba("#6A3550"))
    pat.add_color_stop_rgba(1.0, *hex_rgba("#D8874A"))
    ctx.set_source(pat)
    ctx.rectangle(0, 0, w, 640)
    ctx.fill()
    # skyline
    for i in range(10):
        bx = i * 300 - 60
        bh = 150 + ((i * 61) % 170)
        rect(ctx, bx, 660 - bh, 240, bh + 60, "#1A1526", 0.0)
        for k in range(4):
            if (i * 5 + k * 3) % 4 == 0:
                rect(ctx, bx + 28 + k * 52, 660 - bh + 26 + (k % 2) * 40, 24, 28, "#F2C14E", 0.0, alpha=0.55)
    # ground
    rect(ctx, 0, 660, w, 150, "#2A2229", 3.0)
    he.draw_wall_texture(ctx, 0, 660, w, 150, seed=97, alpha=0.06)
    rect(ctx, 0, FLOOR_STALL, w, h - FLOOR_STALL, "#1D181D", 3.5)
    he._draw_floor_seam(ctx, w, FLOOR_STALL)
    # stall: poles, tarp, counter
    for px in (1290, 1930):
        rect(ctx, px, 360, 18, 460, "#3A2A1E", 3.0)
    poly(ctx, [(1230, 400), (1990, 340), (2030, 430), (1200, 482)], "#2F4A6B", 3.5)
    poly(ctx, [(1230, 400), (1990, 340), (2000, 366), (1222, 428)], "#3B5B82", 0.0, alpha=0.7)
    rect(ctx, 1320, 590, 600, 220, "#4E301D", 3.5)
    he._draw_wood_grain(ctx, 1320, 590, 600, 220, horizontal=False, alpha=0.2)
    rect(ctx, 1300, 574, 640, 24, "#6A4428", 3.2)
    # stove + kettle
    rect(ctx, 1380, 540, 110, 36, "#2B2E33", 3.0)
    circle(ctx, 1435, 536, 16, "#3A7BD5", 0.0, alpha=0.8)
    ctx.move_to(1392, 540)
    ctx.curve_to(1388, 486, 1480, 486, 1478, 540)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#9AA3AD"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    line(ctx, 1478, 512, 1516, 496, "#9AA3AD", 7.0)
    for i in range(3):
        sy = 480 - ((t * 40 + i * 30) % 90)
        ctx.arc(1435 + math.sin(t * 2 + i) * 10, sy, 9 + (480 - sy) * 0.1, 0, TAU)
        ctx.set_source_rgba(0.9, 0.9, 0.95, 0.22 * (1 - (480 - sy) / 90.0))
        ctx.fill()
    # glasses + biscuit jars
    for gx in (1560, 1610, 1660):
        rect(ctx, gx, 540, 26, 34, "#C9D6DF", 2.2, alpha=0.6)
        rect(ctx, gx + 3, 552, 20, 20, "#B5651D", 0.0, alpha=0.9)
    for jx, jc in ((1760, "#C98A2B"), (1840, "#8F3D2E")):
        rect(ctx, jx, 510, 58, 64, jc, 2.8)
        rect(ctx, jx - 4, 498, 66, 14, "#2C2420", 2.4)
    # Hindi tea stall sign
    rect(ctx, 1495, 298, 250, 64, "#E9E2CF", 3.0)
    text(ctx, "गरम चाय", 1620, 344, 42, "#7A2E1E")
    # hanging bulb
    line(ctx, 1620, 440, 1620, 500, "#0A0A0A", 3.0)
    circle(ctx, 1620, 512, 15, "#FFE3A0", 2.5, alpha=0.4 + 0.6 * bulb)
    glow(ctx, 1620, 520, 700, "#FFCF80", 0.30 * bulb)
    # bench (aligned to seated character pelvis at y=738)
    rect(ctx, 600, 736, 430, 22, "#5C3A21", 3.2)
    he._draw_wood_grain(ctx, 600, 736, 430, 22, horizontal=True)
    for lx in (620, 990):
        rect(ctx, lx, 758, 20, 56, "#4A2E1A", 2.8)


# ----------------------------------------------------------------------------------------------
# Engine room wrappers
# ----------------------------------------------------------------------------------------------
def aman_room(ctx, t, w=W, h=H, night=True, bag=True, photo=True):
    he.draw_indian_bedroom(ctx, w, h, t, night=night)
    if photo:
        # framed photo of Maa centered above the bed headboard (clean silhouette separation)
        rect(ctx, 860, 240, 120, 150, "#4B3220", 3.2)
        rect(ctx, 874, 254, 92, 122, "#C9C0B5", 2.2)
        circle(ctx, 920, 294, 22, "#B88262", 2.0)
        poly(ctx, [(880, 376), (900, 320), (940, 320), (960, 376)], "#7B2D36", 2.0)
    if bag:
        from common import draw_bag
        draw_bag(ctx, 1660, 930, scale=1.1)
    # helmet on the bedside table
    ctx.arc(1410, 628, 44, math.pi, 0)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#1C2430"))
    ctx.fill_preserve()
    ink(ctx, 3.0)
    rect(ctx, 1368, 626, 90, 12, "#2B3440", 2.5)


def maa_kitchen(ctx, t, w=W, h=H, night=False, meds=True):
    he.draw_indian_kitchen_room(ctx, w, h, t, night=night)
    if meds:
        # medicine strip + water glass on the counter
        rect(ctx, 1180, 612, 96, 18, "#E9E2CF", 2.2)
        for k in range(5):
            circle(ctx, 1192 + k * 18, 621, 5.5, "#C1121F", 0.0)
        rect(ctx, 1300, 590, 32, 42, "#C9D6DF", 2.2, alpha=0.6)


def saleem_room(ctx, t, w=W, h=H, night=True):
    he.draw_indian_dining_room(ctx, w, h, t, night=night, layer="bg")
    # Solid wooden chair under Saleem (x=1700, seat_y=738, backrest on right)
    rect(ctx, 1742, 578, 18, 308, "#3E2616", 2.8)
    rect(ctx, 1692, 594, 54, 26, "#4D301C", 2.4)
    rect(ctx, 1644, 738, 116, 20, "#563620", 3.0)
    rect(ctx, 1652, 758, 16, 128, "#3E2616", 2.6)
    # helmet + delivery bag by the wall
    from common import draw_bag
    draw_bag(ctx, 2350, 950, scale=1.1, color="#2E7D32")
    ctx.arc(1010, 742, 46, math.pi, 0)
    ctx.close_path()
    ctx.set_source_rgba(*hex_rgba("#1C2430"))
    ctx.fill_preserve()
    ink(ctx, 3.0)


def saleem_room_front(ctx, t, w=W, h=H, night=True, **_):
    he.draw_indian_dining_room(ctx, w, h, t, night=night, layer="fg")


SETS = {
    "street": dict(draw=street, front=street_front, floor=962),
    "stairwell": dict(draw=stairwell, front=None, floor=990),
    "corridor": dict(draw=corridor, front=corridor_front, floor=905),
    "flat304": dict(draw=flat304, front=flat304_front, floor=905),
    "gate_day": dict(draw=gate_day, front=None, floor=900),
    "teastall": dict(draw=teastall, front=None, floor=930),
    "aman_room": dict(draw=aman_room, front=None, floor=950),
    "maa_kitchen": dict(draw=maa_kitchen, front=None, floor=960),
    "saleem_room": dict(draw=saleem_room, front=saleem_room_front, floor=960),
}
