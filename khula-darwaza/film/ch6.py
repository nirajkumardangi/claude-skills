"""Chapter 6 - Aaj raat khatkhatana (sentences 142-174)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_ST, FL_COR, FL_FLAT = S.SETS["street"]["floor"], S.SETS["corridor"]["floor"], S.SETS["flat304"]["floor"]
    phone = dict(skin=F.cast["aman"]["skin"], sleeve=F.cast["aman"]["outfit"])
    note = ["आज रात खटखटाना।"]
    GAP_X, GAP_Y = 1530, 470          # the dark gap of door 304 (stage coords)

    # 1. the order: three words -------------------------------------------------------------------
    F.shot(142, 142, insert=I.insert_phone_order, name="order-third-night",
           args=dict(lines=note, typed=0.0, clock="12:31", ring=[(s(142), 1.0), (e(142), 0.0)],
                     shake=[(s(142), 0.0), (s(142) + 0.4, 1.0), (s(142) + 1.4, 0.0)], **phone),
           cam=[(s(142), 960, 540, 1.0), (e(142), 960, 520, 1.12)],
           fx=[("fade_in", 0.4)])
    F.shot(143, 144, insert=I.insert_phone_order, name="three-words",
           args=dict(lines=note, typed=[(s(143), 0.0), (e(144), 999.0)], clock="12:31", **phone),
           cam=[(s(143), 960, 600, 1.5), (e(144), 960, 630, 1.8)],
           fx=[("pulse", s(144), 2.6, 0.4)])

    # 2. he goes; he knocks ----------------------------------------------------------------------
    veh = dict(x=2600, y=FL_ST, scale=1.3, facing="left", light=1.0, exhaust=1.0, rider="aman",
               keys=[(s(145), dict(x=2600)), (e(145), dict(x=1250))])
    F.shot(145, 145, set="street", name="phir-gaya", vehicles=[veh],
           actors=dict(aman=A(F, "aman", posture="sitting", pose="reach", emotion="scared", mouth="closed")),
           cam=[(s(145), 1900, 640, 1.15), (e(145), 1420, 660, 1.3)],
           args=dict(rain=1.0, lamp=1.0, win304=0.9))
    am = A(F, "aman", x=1385, pose="reach", emotion="scared", tremble=0.3)
    am.set(s(146), x=1385).set(e(158), x=1385)
    F.shot(146, 146, set="corridor", name="knock-1", actors=dict(aman=am),
           cam=[(s(146), 1520, 600, 1.6), (e(146), 1540, 590, 1.75)],
           args=dict(door_open=0.0, peek=0.0, light=1.0),
           fx=[("knock", s(146), e(146), 1520, 470)])
    F.shot(147, 147, set="corridor", name="door-opens", actors=dict(aman=am),
           cam=[(s(147), 1560, 560, 1.8), (e(147), 1580, 540, 2.0)],
           args=dict(door_open=[(s(147), 0.0), (e(147), 0.45)], peek=1.0, figure=0.0, light=1.0))
    F.shot(148, 149, set="corridor", name="tum-wahi-rider-ho", actors=dict(aman=am),
           cam=[(s(148), 1500, 560, 1.6), (e(149), 1540, 520, 1.9)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0),
           fx=[("voice", s(148), e(149) + 0.1, GAP_X, GAP_Y, "#E63946")])
    F.shot(150, 150, set="corridor", name="haan", actors=dict(aman=am),
           cam=[(s(150), 1390, 470, 1.9), (e(150), 1400, 460, 2.05)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0))
    F.shot(151, 151, set="corridor", name="kitne-logon-ko", actors=dict(aman=am),
           cam=[(s(151), 1570, 520, 2.0), (e(151), 1580, 500, 2.2)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0),
           fx=[("voice", s(151), e(151) + 0.1, GAP_X, GAP_Y, "#E63946")])
    F.shot(152, 152, set="corridor", name="kisi-ko-nahi", actors=dict(aman=am),
           cam=[(s(152), 1390, 470, 1.9), (e(152), 1400, 460, 2.05)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0))
    F.shot(153, 154, set="corridor", name="jhooth-mat-bolo", actors=dict(aman=am),
           cam=[(s(153), 1560, 520, 2.0), (e(154), 1580, 490, 2.35)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0),
           fx=[("voice", s(153), e(154) + 0.1, GAP_X, GAP_Y, "#E63946"), ("pulse", s(154), 1.8, 0.45)])
    am.set(s(155), pose="throat", tremble=1.0, sweat=True)
    am.set(s(156), pose="reach")
    F.shot(155, 155, set="corridor", name="gala-sookh-gaya", actors=dict(aman=am),
           cam=[(s(155), 1390, 450, 2.2), (e(155), 1400, 440, 2.4)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0))
    F.shot(156, 156, set="corridor", name="tumhe-kaise-pata", actors=dict(aman=am),
           cam=[(s(156), 1390, 470, 1.9), (e(156), 1400, 460, 2.05)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0))
    F.shot(157, 157, set="corridor", name="wo-yahin-chahta-hai", actors=dict(aman=am),
           cam=[(s(157), 1560, 520, 2.0), (e(157), 1580, 500, 2.2)],
           args=dict(door_open=0.45, peek=1.0, figure=1.0, light=1.0),
           fx=[("voice", s(157), e(157) + 0.1, GAP_X, GAP_Y, "#E63946")])
    F.shot(158, 158, set="corridor", name="door-shut", actors=dict(aman=am),
           cam=[(s(158), 1540, 560, 1.7), (e(158), 1520, 570, 1.6)],
           args=dict(door_open=[(s(158), 0.45), (s(158) + 0.35, 0.0)], peek=1.0, figure=1.0, light=1.0),
           fx=[("shake", s(158) + 0.3, 0.5, 12.0)])

    # 3. ear to the door; footsteps; water ---------------------------------------------------------
    am.set(s(159), posture="leaning", pose="ear", tremble=0.0, x=1420)
    F.shot(159, 159, set="corridor", name="ear-on-door", actors=dict(aman=am),
           cam=[(s(159), 1520, 520, 1.9), (e(159), 1530, 500, 2.1)],
           args=dict(door_open=0.0, peek=0.0, light=1.0))
    mg = A(F, "megha", x=560, back_view=True, mouth="closed", scale=1.35)
    mg.set(s(160), x=560).go(s(160), e(161), 1420, pose="idle")
    F.shot(160, 160, set="flat304", name="kadam", actors=dict(megha=mg),
           cam=[(s(160), 800, 560, 1.2), (e(160), 1050, 580, 1.35)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.3, moon=1.0))
    F.shot(161, 161, set="flat304", name="halke-kadam", actors=dict(megha=mg),
           cam=[(s(161), 1050, 610, 1.06), (e(161), 1290, 620, 1.12)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.3, moon=1.0))
    F.shot(162, 163, insert=I.insert_tap, name="paani-ki-aawaz",
           args=dict(flow=[(s(162), 0.25), (s(163), 1.0), (e(163), 1.0)]),
           cam=[(s(162), 960, 540, 1.0), (e(163), 960, 600, 1.3)])

    # 4. he knocks again; no answer; he peeks -----------------------------------------------------
    am.set(s(164), posture="standing", pose="reach", x=1385, tremble=0.3)
    F.shot(164, 164, set="corridor", name="knock-2", actors=dict(aman=am),
           cam=[(s(164), 1520, 600, 1.6), (e(164), 1540, 590, 1.75)],
           args=dict(door_open=0.0, peek=0.0, light=1.0),
           fx=[("knock", s(164), e(164), 1520, 470)])
    F.shot(165, 165, set="corridor", name="no-answer", actors=dict(aman=am),
           cam=[(s(165), 1500, 580, 1.5), (e(165), 1480, 570, 1.6)],
           args=dict(door_open=0.0, peek=0.0, light=[(s(165), 1.0), (s(165) + 0.5, 0.4), (s(165) + 0.7, 1.0)]))
    am.set(s(166), pose="idle", x=1400)
    F.shot(166, 166, set="corridor", name="peek", actors=dict(aman=am),
           cam=[(s(166), 1560, 540, 1.8), (e(166), 1600, 500, 2.4)],
           args=dict(door_open=[(s(166), 0.0), (e(166), 0.26)], peek=1.0, figure=0.0, light=1.0))

    # 5. the empty room and the cloth that moves --------------------------------------------------
    F.shot(167, 167, set="flat304", name="kamra-khali",
           cam=[(s(167), 1000, 540, 1.0), (e(167), 1100, 540, 1.12)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.5, moon=1.0))
    F.shot(168, 168, set="flat304", name="safed-kapda",
           cam=[(s(168), 1400, 420, 1.7), (e(168), 1400, 400, 1.9)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.8, moon=1.0))
    F.shot(169, 170, set="flat304", name="hil-raha-tha",
           cam=[(s(169), 1500, 430, 1.6), (s(170), 1750, 470, 1.3), (e(170), 1900, 480, 1.25)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=[(s(169), 0.8), (e(170), 2.2)], moon=1.0),
           fx=[("pulse", s(170), 3.4, 0.4)])

    # 6. he sits on the stairs --------------------------------------------------------------------
    am2 = A(F, "aman", x=730, y=900, scale=1.25, facing="left", posture="stairs", pose="idle",
            emotion="scared", sweat=True, tremble=0.6)
    am2.set(s(171), x=730).set(e(174), x=730)
    F.shot(171, 171, set="stairwell", name="sits-on-stairs", actors=dict(aman=am2),
           cam=[(s(171), 840, 710, 1.3), (e(171), 800, 695, 1.5)],
           args=dict(wet=1.0, bulb=1.0))
    am2.set(s(172), tremble=1.4)
    F.shot(172, 172, set="stairwell", name="ghutne-kaampe", actors=dict(aman=am2),
           cam=[(s(172), 710, 760, 2.0), (e(172), 700, 750, 2.2)],
           args=dict(wet=1.0, bulb=1.0))
    F.shot(173, 173, set="stairwell", name="vivek-kaun-hai", actors=dict(aman=am2),
           cam=[(s(173), 730, 565, 2.1), (e(173), 725, 550, 2.4)],
           args=dict(wet=1.0, bulb=[(s(173), 1.0), (s(173) + 0.6, 0.3), (s(173) + 0.8, 1.0)]),
           fx=[("pulse", s(173), 2.2, 0.4)])
    F.shot(174, 174, set="gate_day", name="vivek-memory",
           actors=dict(vivek=A(F, "vivek", x=1440, pose="idle", emotion="human_villain")),
           cam=[(s(174), 1440, 470, 1.9), (e(174), 1440, 450, 2.3)],
           fx=[("sepia", 1.0), ("pulse", s(174), 2.4, 0.4)])
