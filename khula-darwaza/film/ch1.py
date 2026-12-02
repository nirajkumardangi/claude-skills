"""Chapter 1 - Aadhi raat ka order (sentences 0-31)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_ST, FL_FLAT = S.SETS["street"]["floor"], S.SETS["flat304"]["floor"]
    note = ["KHATKHATANA MAT.", "DARWAZA KHULA HAI."]
    phone = dict(skin=F.cast["aman"]["skin"], sleeve=F.cast["aman"]["outfit"])

    # 1. the order lands on his phone -----------------------------------------------------------
    F.shot(0, 1, insert=I.insert_phone_order, name="order-card",
           args=dict(lines=note, typed=0.0, flat_pulse=[(s(0), 0.0), (s(1), 1.0), (s(1) + 0.25, 0.0)],
                     ring=[(s(0), 1.0), (e(1), 0.0)],
                     shake=[(s(0), 0.0), (s(0) + 0.4, 1.0), (s(0) + 1.5, 0.0)], **phone),
           cam=[(s(0), 960, 560, 1.0), (e(1), 960, 520, 1.12)],
           fx=[("fade_in", 0.5)])
    F.shot(2, 4, insert=I.insert_phone_order, name="order-note",
           args=dict(lines=note, typed=[(s(2) - 0.3, 0.0), (s(4) + 0.2, 999.0)],
                     flat_pulse=0.0, ring=0.0, **phone),
           cam=[(s(2), 960, 600, 1.3), (e(4), 960, 630, 1.62)],
           fx=[("pulse", s(3), 3.2, 0.35)])

    # 2. Aman steps out with the bag into the rain ----------------------------------------------
    aman = A(F, "aman", x=430, pose="holding_bag", prop="bag", emotion="scared")
    aman.set(s(5), x=430).set(e(5), x=430).go(s(5) + 0.25, e(5) + 0.9, 760)
    F.shot(5, 5, set="street", name="street-aman", actors=dict(aman=aman),
           props=[dict(type="bike", x=170, y=FL_ST, scale=1.3, light=0.0, facing="right")],
           cam=[(s(5), 560, 640, 1.3), (e(5) + 0.9, 700, 650, 1.4)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(5), e(5), "RAAT KE 12:47", 1340, 220, 66, "#FFD166")])

    # 3. the bike stops outside Shanti Niwas ----------------------------------------------------
    veh = dict(x=2600, y=FL_ST, scale=1.3, facing="left", light=1.0, exhaust=1.0, rider="aman",
               keys=[(s(6), dict(x=2600)), (e(6), dict(x=1230)), (e(6) + 0.4, dict(exhaust=0.0))])
    F.shot(6, 6, set="street", name="bike-arrives", vehicles=[veh],
           actors=dict(aman=A(F, "aman", posture="sitting", pose="reach", emotion="scared", mouth="closed")),
           cam=[(s(6), 1750, 640, 1.15), (e(6), 1420, 660, 1.3)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(6) + 0.5, e(6), "SHANTI NIWAS", 1330, 250, 72, "#FFD166")])

    # 4. he checks the time; the guard is asleep -------------------------------------------------
    a2 = A(F, "aman", x=1080, pose="holding_phone", prop="phone", emotion="scared")
    a2.set(s(7), x=1080).set(e(8), x=1080)
    F.shot(7, 8, set="street", name="watch", actors=dict(aman=a2),
           props=[dict(type="bike", x=1330, y=FL_ST, scale=1.3, light=0.0, facing="left")],
           cam=[(s(7), 1090, 660, 1.75), (e(8), 1110, 670, 1.9)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(7) + 0.2, e(8), "12:52 AM", 520, 190, 72, "#FFD166")])
    F.shot(9, 9, set="street", name="guard-asleep",
           actors=dict(ramu=A(F, "ramu", x=1958, y=874, scale=1.2, posture="sitting", pose="idle",
                             eyes_closed=True, mouth="closed")),
           cam=[(s(9), 1880, 660, 1.85), (e(9), 1910, 670, 2.05)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(9) + 0.1, e(9), "ZZZ...", 1500, 300, 66, "#C9D6DF")])

    # 5. wet stairs ------------------------------------------------------------------------------
    a3 = A(F, "aman", x=420, pose="holding_bag", prop="bag", emotion="scared", on_stairs=True, scale=1.25)
    a3.set(s(10), x=420).go(s(10), e(11), 1560)
    F.shot(10, 11, set="stairwell", name="stairs", actors=dict(aman=a3),
           cam=[(s(10), 760, 700, 1.35), (e(11), 1300, 580, 1.35)],
           args=dict(wet=1.0, bulb=1.0),
           fx=[("callout", s(11), e(11), "CHIPCHIPA", 1500, 300, 62, "#9CC3E6")])

    # 6. third floor; the door really is open ----------------------------------------------------
    a4 = A(F, "aman", x=2380, pose="holding_bag", prop="bag", emotion="scared", scale=1.35)
    a4.set(s(12), x=2380).go(s(12), e(12) + 0.5, 2060)
    F.shot(12, 12, set="corridor", name="third-floor", actors=dict(aman=a4),
           cam=[(s(12), 2300, 560, 1.25), (e(12) + 0.5, 2180, 560, 1.3)],
           args=dict(door_open=0.18, peek=0.0),
           fx=[("callout", s(12), e(12), "3RD FLOOR", 760, 170, 64, "#C9B68C")])
    a4b = A(F, "aman", x=2060, pose="holding_bag", prop="bag", emotion="scared", scale=1.35)
    a4b.set(s(13), x=2060).go(s(13), e(13), 1900).set(e(14), x=1900)
    F.shot(13, 14, set="corridor", name="door-ajar", actors=dict(aman=a4b),
           cam=[(s(13), 1900, 580, 1.35), (e(14), 1650, 560, 1.8)],
           args=dict(door_open=[(s(13), 0.18), (e(14), 0.24)], peek=0.0),
           fx=[("callout", s(13) + 0.2, e(14), "KHULA HAI", 600, 200, 72, "#E63946")])

    # 7. he pushes the door; darkness; a woman in white, back to us ------------------------------
    a5 = A(F, "aman", x=1390, pose="reach", emotion="scared", scale=1.35)
    a5.set(s(15), x=1390).set(e(15), x=1430)
    F.shot(15, 15, set="corridor", name="push-door", actors=dict(aman=a5),
           cam=[(s(15), 1520, 660, 1.55), (e(15), 1560, 650, 1.8)],
           args=dict(door_open=[(s(15), 0.24), (e(15), 0.80)], peek=1.0, figure=0.0, light=1.0))
    F.shot(16, 16, set="flat304", name="andhera",
           cam=[(s(16), 900, 540, 1.0), (e(16), 1010, 540, 1.14)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.6, moon=1.0),
           fx=[("fade_in", 0.35), ("callout", s(16) + 0.1, e(16), "ANDHERA", 960, 200, 78, "#C9D6DF")])

    megha = A(F, "megha", x=1250, back_view=True, mouth="closed", scale=1.35)
    megha.set(s(17), x=1250).set(e(20), x=1250)
    F.shot(17, 20, set="flat304", name="woman-in-white", actors=dict(megha=megha),
           cam=[(s(17), 1010, 540, 1.1), (s(18), 1180, 580, 1.5), (s(19), 1240, 430, 2.3),
                (e(20), 1180, 560, 1.45)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.6, moon=1.0),
           fx=[("flash", s(17), 0.3, 0.5), ("pulse", s(17) + 0.1, 1.6, 0.5),
               ("callout", s(18), e(18), "SAFED KURTA", 1560, 250, 58, "#F5F5F5"),
               ("callout", s(19), e(19), "KHULE BAAL", 1010, 250, 58, "#F5F5F5"),
               ("callout", s(20) + 0.3, e(20), "DEEWAR KI TARAF", 500, 880, 54, "#C9D6DF")])

    # 8. the bag slips; she speaks without turning -----------------------------------------------
    a6 = A(F, "aman", x=760, pose="holding_bag", prop="bag", emotion="scared", tremble=1.0)
    a6.set(s(21), x=760).set(s(21) + 1.0, pose="scared_hands", prop="none", tremble=0.5)
    F.shot(21, 21, set="flat304", name="bag-slips", actors=dict(aman=a6),
           cam=[(s(21), 780, 610, 1.65), (e(21), 800, 600, 1.8)],
           props=[dict(type="bag", x=850, y=FL_FLAT + 40, scale=1.1, drop=(FL_FLAT - 150, 0.6),
                       t0=s(21) + 0.8, t1=e(21) + 0.3)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.6, moon=1.0),
           fx=[("callout", s(21) + 0.5, e(21), "BAG PHISLA", 1330, 250, 62, "#FFD166")])
    a6b = A(F, "aman", x=760, pose="scared_hands", emotion="scared", tremble=0.5)
    m2 = A(F, "megha", x=1250, back_view=True, scale=1.35)
    F.shot(22, 23, set="flat304", name="she-speaks", actors=dict(aman=a6b, megha=m2),
           cam=[(s(22), 1040, 600, 1.35), (e(23), 1010, 560, 1.45)],
           props=[dict(type="bag", x=850, y=FL_FLAT + 40, scale=1.1)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.6, moon=1.0),
           fx=[("voice", s(23), e(23) + 0.1, 1250, 520, "#E63946"),
               ("callout", s(23), e(23), '"BAG DARWAZE PAR RAKH DO"', 960, 180, 62, "#F5F5F5")])

    # 9. he puts the bag down, fingers shaking; she warns him; he runs ---------------------------
    a7 = A(F, "aman", x=800, posture="floor", pose="idle", emotion="scared", tremble=1.0, scale=1.35)
    a7.set(s(24), x=800).set(e(25), x=800)
    F.shot(24, 25, set="flat304", name="bag-down", actors=dict(aman=a7),
           cam=[(s(24), 860, 700, 1.7), (e(25), 880, 690, 1.9)],
           props=[dict(type="bag", x=930, y=FL_FLAT + 40, scale=1.1)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.6, moon=1.0),
           fx=[("callout", s(25), e(25), "KAAMPTE HAATH", 1250, 240, 58, "#C9D6DF")])
    F.shot(26, 27, set="flat304", name="warning", actors=dict(megha=A(F, "megha", x=1250, back_view=True)),
           cam=[(s(26), 1250, 480, 2.2), (e(27), 1250, 450, 2.6)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.8, moon=1.0),
           fx=[("voice", s(27), e(27) + 0.1, 1250, 420, "#E63946"), ("pulse", s(26), 2.4, 0.45),
               ("callout", s(27), e(27), '"KISI KO MAT BATANA"', 960, 180, 70, "#E63946")])
    a8 = A(F, "aman", x=1180, pose="idle", emotion="scared", scale=1.35, tremble=0.6)
    a8.set(s(28), x=1180, facing="right").go(s(28) + 0.25, g(28), 860, pose="idle")
    F.shot(28, 28, set="corridor", name="turns-back", actors=dict(aman=a8),
           cam=[(s(28), 1340, 600, 1.4), (g(28), 1150, 610, 1.35)],
           args=dict(door_open=0.9, peek=1.0, figure=1.0, cloth_sway=0.8),
           fx=[("shake", s(28) + 0.25, 0.8, 8.0)])
    a9 = A(F, "aman", x=1500, pose="idle", emotion="scared", scale=1.25, on_stairs=True, tremble=0.5)
    a9.set(s(29), x=1500).go(s(29), e(29), 700)
    F.shot(29, 29, set="stairwell", name="runs-down", actors=dict(aman=a9),
           cam=[(s(29), 1250, 600, 1.25), (e(29), 900, 660, 1.25)],
           args=dict(wet=1.0, bulb=1.0),
           fx=[("callout", s(29), e(29), "BHAAG", 1500, 260, 76, "#FFD166")])

    # 10. questions on the stairs ----------------------------------------------------------------
    a10 = A(F, "aman", x=640, on_stairs=True, scale=1.25, emotion="scared", pose="idle")
    a10.set(s(30), x=640, facing="left").go(s(30), e(30), 520, facing="left")
    a10.set(s(31), x=520, facing="right", emotion="scared", tremble=0.6)
    F.shot(30, 31, set="stairwell", name="who-was-she", actors=dict(aman=a10),
           cam=[(s(30), 760, 640, 1.5), (e(31), 740, 620, 1.7)],
           args=dict(wet=1.0, bulb=[(s(30), 1.0), (s(31), 0.6), (s(31) + 0.1, 1.0), (s(31) + 0.2, 0.25),
                                    (s(31) + 0.45, 0.8), (s(31) + 0.6, 0.15)]),
           fx=[("pulse", s(30), 4.2, 0.35),
               ("callout", s(30), e(30), "WOH KAUN THI?", 1330, 300, 72, "#E63946"),
               ("callout", s(31), e(31), "DARWAZA KHULA KYUN?", 1330, 300, 60, "#E63946")])
