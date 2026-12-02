"""Chapter 2 - Agli raat (sentences 32-58)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_ST = S.SETS["street"]["floor"]
    note = ["KHATKHATANA MAT.", "DARWAZA KHULA HAI."]
    phone = dict(skin=F.cast["aman"]["skin"], sleeve=F.cast["aman"]["outfit"])

    # 1. no sleep; the door and the woman behind his eyelids ------------------------------------
    a1 = A(F, "aman", x=1190, y=850, scale=1.2, posture="sitting", pose="idle", emotion="scared")
    a1.set(s(32), x=1190).set(e(32), x=1190)
    F.shot(32, 32, set="aman_room", name="no-sleep", actors=dict(aman=a1),
           cam=[(s(32), 1250, 620, 1.25), (e(32), 1230, 600, 1.45)],
           args=dict(night=True),
           fx=[("callout", s(32) + 0.3, e(32), "NEEND NAHI AAYI", 440, 220, 62, "#C9D6DF")])
    a2 = A(F, "aman", x=1190, y=850, scale=1.2, posture="sitting", pose="idle", emotion="scared")
    a2.set(s(33), x=1190).set(s(33) + 1.1, eyes_closed=True).set(e(33), eyes_closed=True)
    F.shot(33, 33, set="aman_room", name="eyes-close", actors=dict(aman=a2),
           cam=[(s(33), 1200, 520, 1.9), (s(33) + 1.6, 1200, 510, 2.1)],
           args=dict(night=True),
           switch=[(s(33) + 1.7, dict(
               name="memory-door", set="corridor", actors={}, args=dict(door_open=0.45, peek=1.0),
               cam=[(s(33) + 1.7, 1620, 560, 1.5), (e(33), 1620, 540, 1.9)],
               fx=[("sepia", 1.0), ("flash", s(33) + 1.7, 0.25, 0.6),
                   ("callout", s(33) + 1.9, e(33), "WO DARWAZA", 620, 230, 72, "#E63946")]))])
    F.shot(34, 34, set="flat304", name="memory-woman",
           actors=dict(megha=A(F, "megha", x=1250, back_view=True, mouth="closed")),
           cam=[(s(34), 1250, 520, 1.6), (e(34), 1250, 480, 2.0)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.8, moon=1.0),
           fx=[("sepia", 1.0), ("pulse", s(34), 1.6, 0.28), ("flash", s(34), 0.2, 0.5),
               ("callout", s(34) + 0.1, e(34), "WOH AURAT", 600, 240, 76, "#E63946")])

    # 2. morning call with Maa ------------------------------------------------------------------
    maa = A(F, "maa", x=1150, pose="holding_phone", prop="phone", emotion="smile")
    maa.set(s(35), x=1150).set(e(37), x=1150)
    F.shot(35, 35, set="maa_kitchen", name="maa-call", actors=dict(maa=maa),
           cam=[(s(35), 1200, 600, 1.3), (e(35), 1170, 590, 1.45)],
           args=dict(night=False),
           fx=[("callout", s(35), e(35), "SUBAH", 560, 300, 66, "#FFD166")])
    F.shot(36, 36, set="maa_kitchen", name="maa-asks", actors=dict(maa=maa),
           cam=[(s(36), 1160, 520, 1.9), (e(36), 1150, 510, 2.05)],
           args=dict(night=False),
           fx=[("callout", s(36), e(36), '"KYA BAAT HAI, BETA?"', 960, 170, 62, "#F5F5F5")])
    am = A(F, "aman", x=1190, y=850, scale=1.2, posture="sitting", pose="holding_phone", prop="phone",
           emotion="sad")
    am.set(s(37), x=1190).set(e(37), x=1190)
    F.shot(37, 37, set="aman_room", name="aman-hides", actors=dict(aman=am),
           cam=[(s(37), 1200, 470, 1.8), (e(37), 1210, 460, 1.95)],
           args=dict(night=False),
           fx=[("callout", s(37), e(37), '"KUCH NAHI, MAA"', 480, 200, 64, "#F5F5F5")])

    # 3. evening: the same order again; he skips it ----------------------------------------------
    F.shot(38, 39, insert=I.insert_phone_order, name="order-again",
           args=dict(lines=note, typed=999.0, flat_pulse=[(s(38), 0.0), (s(39), 1.0), (s(39) + 0.25, 0.0)],
                     ring=[(s(38), 1.0), (e(39), 0.0)], clock="8:14 PM", **phone),
           cam=[(s(38), 960, 540, 1.0), (s(39), 960, 520, 1.15), (e(39), 960, 500, 1.3)],
           fx=[("pulse", s(39), 1.2, 0.4)])
    F.shot(40, 40, insert=I.insert_phone_order, name="order-skipped",
           args=dict(lines=note, typed=999.0, clock="8:14 PM", press=[(s(40) + 1.2, 0.0), (s(40) + 1.45, 1.0)],
                     tap=[(s(40) + 1.2, 0.0), (s(40) + 1.45, 0.35), (e(40) + 0.2, 2.0)], **phone),
           cam=[(s(40), 960, 640, 1.45), (e(40), 1040, 700, 1.75)],
           fx=[("callout", s(40) + 1.5, e(40), "ORDER CHHODA", 960, 170, 70, "#FFD166")])

    # 4. Guddu gets the order and comes back shaken ----------------------------------------------
    v1 = dict(x=700, y=FL_ST, scale=1.3, facing="right", light=1.0, exhaust=1.0, body="#2E7D32",
              rider="guddu", keys=[(s(41), dict(x=700)), (e(41), dict(x=2300))])
    F.shot(41, 41, set="street", name="guddu-goes", vehicles=[v1],
           actors=dict(guddu=A(F, "guddu", posture="sitting", pose="reach", mouth="closed", emotion="smile")),
           cam=[(s(41), 900, 650, 1.2), (e(41), 1500, 650, 1.2)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(41), e(41), "GUDDU KO MILA", 960, 190, 70, "#FFD166")])
    v2 = dict(x=2600, y=FL_ST, scale=1.3, facing="left", light=1.0, exhaust=1.0, body="#2E7D32",
              rider="guddu", keys=[(s(42), dict(x=2600)), (e(42), dict(x=1420)), (e(42) + 0.4, dict(exhaust=0.0))])
    F.shot(42, 42, set="street", name="guddu-returns", vehicles=[v2],
           actors=dict(guddu=A(F, "guddu", posture="sitting", pose="reach", mouth="closed", emotion="scared")),
           cam=[(s(42), 1900, 650, 1.15), (e(42), 1500, 660, 1.3)],
           args=dict(rain=0.0, lamp=1.0))
    g1 = A(F, "guddu", x=1300, pose="idle", emotion="scared", sweat=True)
    g1.set(s(43), x=1300).set(e(43), x=1300)
    F.shot(43, 43, set="street", name="guddu-sweat", actors=dict(guddu=g1),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(43), 1310, 520, 2.1), (e(43), 1300, 500, 2.3)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(43), e(43), "PASINA", 1500, 240, 66, "#9CC3E6")])

    # 5. what happened at 304 ---------------------------------------------------------------------
    am2 = A(F, "aman", x=960, pose="idle", emotion="scared")
    gu2 = A(F, "guddu", x=1300, pose="idle", emotion="scared", sweat=True)
    am2.set(s(44), x=960, facing="right").set(e(53), x=960, facing="right")
    gu2.set(s(44), x=1300, facing="left").set(e(51), x=1300, facing="left")
    F.shot(44, 44, set="street", name="kya-hua", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(44), 1000, 480, 1.85), (e(44), 1010, 470, 1.95)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(44), e(44), '"KYA HUA?"', 700, 170, 66, "#F5F5F5")])
    gu2.set(s(45), pose="talking")
    F.shot(45, 45, set="street", name="koi-nahi-rehta", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(45), 1250, 480, 1.85), (e(45), 1240, 470, 2.0)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(45), e(45), '"US FLAT MEIN KOI NAHI REHTA"', 960, 160, 58, "#E63946")])
    am2.set(s(46), pose="pointing")
    F.shot(46, 48, set="street", name="khatkhataya", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(46), 1130, 570, 1.5), (s(47), 1150, 560, 1.6), (e(48), 1130, 570, 1.5)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(46), e(46), '"TU NE KHATKHATAYA?"', 960, 140, 62, "#F5F5F5"),
               ("callout", s(47), e(47), '"KHATKHATAYA."', 960, 140, 62, "#FFD166"),
               ("callout", s(48), e(48), '"AUR?"', 960, 140, 70, "#F5F5F5")])
    gu2.set(s(49), pose="scared_hands", tremble=0.6)
    F.shot(49, 49, set="street", name="darwaza-band", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(49), 1260, 480, 1.9), (e(49), 1250, 470, 2.1)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("pulse", s(49), 2.0, 0.4),
               ("callout", s(49), e(49), '"ANDAR SE KISI NE BAND KAR DIYA"', 960, 160, 54, "#E63946")])
    am2.set(s(50), pose="idle", sweat=True, tremble=0.5)
    F.shot(50, 50, set="street", name="aman-sweat", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(50), 960, 470, 2.1), (e(50), 970, 460, 2.3)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(50), e(50), "GARDAN PAR PASINA", 1300, 150, 58, "#9CC3E6")])
    am2.set(s(51), emotion="scared", tremble=1.0)
    F.shot(51, 51, set="street", name="maine-dekha-tha", actors=dict(aman=am2, guddu=gu2),
           props=[dict(type="bike", x=1640, y=FL_ST, scale=1.3, light=0.0, facing="left", body="#2E7D32")],
           cam=[(s(51), 1000, 480, 1.8), (e(51), 1010, 470, 2.0)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(51), e(51), '"PAR MAINE TO USE DEKHA THA"', 960, 160, 58, "#F5F5F5")])

    # 6. Guddu rides off: "three months locked" --------------------------------------------------
    v3 = dict(x=1500, y=FL_ST, scale=1.3, facing="right", light=1.0, exhaust=1.0, body="#2E7D32",
              rider="guddu", keys=[(s(52), dict(x=1500)), (s(53), dict(x=1560)), (e(53), dict(x=2500))])
    F.shot(52, 53, set="street", name="taala", vehicles=[v3],
           actors=dict(guddu=A(F, "guddu", posture="sitting", pose="reach", emotion="scared", sweat=True)),
           cam=[(s(52), 1560, 640, 1.5), (s(53), 1600, 640, 1.45), (e(53), 2000, 650, 1.25)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(53), e(53), '"3 MAHINE SE TAALA HAI"', 960, 170, 62, "#E63946")])
    am3 = A(F, "aman", x=960, pose="idle", emotion="scared", sweat=True, tremble=0.4)
    am3.set(s(54), x=960).set(e(54), x=960)
    F.shot(54, 54, set="street", name="aman-silent", actors=dict(aman=am3),
           cam=[(s(54), 960, 480, 1.9), (e(54), 960, 470, 2.1)],
           args=dict(rain=0.0, lamp=1.0))

    # 7. the voice was alive; then who stood in the locked flat? ---------------------------------
    F.shot(55, 56, set="flat304", name="memory-voice",
           actors=dict(megha=A(F, "megha", x=1250, back_view=True, mouth="closed")),
           cam=[(s(55), 1180, 540, 1.4), (s(56), 1250, 480, 2.2), (e(56), 1250, 460, 2.4)],
           args=dict(mode="dark", cloth=1.0, cloth_sway=0.8, moon=1.0),
           fx=[("sepia", 1.0), ("voice", s(56), e(56) + 0.1, 1250, 470, "#E63946"),
               ("callout", s(56), e(56), '"BAG DARWAZE PAR RAKH DO"', 960, 170, 62, "#F5F5F5")])
    am4 = A(F, "aman", x=960, pose="idle", emotion="scared", sweat=True, tremble=0.6)
    am4.set(s(57), x=960).set(e(57), x=960)
    F.shot(57, 57, set="street", name="zinda-aawaz", actors=dict(aman=am4),
           cam=[(s(57), 960, 480, 1.9), (e(57), 960, 470, 2.1)],
           args=dict(rain=0.0, lamp=1.0),
           fx=[("callout", s(57), e(57), "ZINDA INSAAN KI AAWAZ", 960, 160, 60, "#7CE38B")])
    F.shot(58, 58, set="corridor", name="locked-flat",
           cam=[(s(58), 1620, 560, 1.3), (e(58), 1560, 520, 1.9)],
           props=[dict(type="lock", x=1502, y=520, scale=1.5)],
           args=dict(door_open=0.0, peek=0.0, light=[(s(58), 1.0), (s(58) + 0.5, 0.3), (s(58) + 0.6, 1.0),
                                                      (s(58) + 0.8, 0.2), (s(58) + 1.0, 0.6)]),
           fx=[("pulse", s(58), 2.2, 0.5),
               ("callout", s(58) + 0.1, e(58), "KAUN KHAADA THA?", 1400, 250, 70, "#E63946")])
