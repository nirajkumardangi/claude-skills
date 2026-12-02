"""Chapter 8 - Megha ka sach (sentences 204-232)."""
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_FLAT = S.SETS["flat304"]["floor"]
    MX, AX = 1720, 760
    ROOM = dict(mode="lit", cloth=1.0, cloth_sway=0.15, diya=1.0, box=1.0, box_open=0.5, speaker=1.0,
                mattress=1.0, moon=1.0, box_x=1500, diya_x=1620)
    AJAR = dict(door_open=0.8, peek=1.0, interior_light=1.0, diya=1.0, figure=0.0, light=1.0, cloth_sway=0.15)

    # 1. that night: the door of 304 is open --------------------------------------------------
    a = A(F, "aman", x=1300, pose="idle", emotion="scared", facing="right")
    a.set(s(204), x=1300).set(s(206), x=1120)
    F.shot(204, 204, set="corridor", name="phir-304", actors=dict(aman=a),
           cam=[(s(204), 1480, 540, 1.25), (e(204), 1500, 520, 1.45)],
           args=dict(AJAR),
           fx=[("callout", s(204), e(204), "US RAAT PHIR 304", 480, 800, 66, "#FFD166")])
    F.shot(205, 205, set="corridor", name="darwaza-khula", actors=dict(aman=a),
           cam=[(s(205), 1580, 540, 1.9), (e(205), 1590, 520, 2.2)],
           args=dict(AJAR),
           fx=[("callout", s(205), e(205), "DARWAZA KHULA THA", 1450, 830, 60, "#C9D6DF")])
    F.shot(206, 206, set="corridor", name="diya-jala", actors=dict(aman=a),
           cam=[(s(206), 1545, 690, 2.6), (e(206), 1545, 680, 3.0)],
           args=dict(AJAR),
           fx=[("callout", s(206), e(206), "ANDAR DIYA JAL RAHA THA", 1560, 240, 52, "#FFD166")])

    # 2. inside: the woman on the floor, the diya, the iron box --------------------------------
    m = A(F, "megha", x=MX, y=FL_FLAT + 50, scale=1.35, posture="floor", pose="idle", emotion="neutral",
          facing="left")
    m.set(s(207), x=MX).set(e(231), x=MX)
    am = A(F, "aman", x=560, pose="idle", emotion="scared", facing="right")
    am.set(s(207), x=560).go(s(209), e(209) + 0.3, AX)
    F.shot(207, 207, set="flat304", name="aurat-baithee", actors=dict(megha=m, aman=am),
           cam=[(s(207), 1600, 620, 1.5), (e(207), 1620, 600, 1.7)],
           args=dict(ROOM),
           fx=[("callout", s(207), e(207), "AURAT FARSH PAR BAITHI THI", 1320, 150, 56, "#C9D6DF")])
    F.shot(208, 208, set="flat304", name="lohe-ka-dibba", actors=dict(megha=m, aman=am),
           cam=[(s(208), 1540, 760, 2.2), (e(208), 1540, 750, 2.5)],
           args=dict(ROOM),
           fx=[("callout", s(208), e(208), "LOHE KA DIBBA", 420, 420, 64, "#C9D6DF")])
    m.set(s(209), pose="blessing")
    F.shot(209, 209, set="flat304", name="andar-bulaya", actors=dict(megha=m, aman=am),
           cam=[(s(209), 1700, 580, 1.9), (e(209), 1690, 570, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(209), e(209), "USNE AMAN KO ANDAR BULAYA", 1250, 110, 52, "#FFD166")])
    m.set(s(210), pose="idle")
    F.shot(210, 210, set="flat304", name="mera-naam-megha", actors=dict(megha=m, aman=am),
           cam=[(s(210), 1720, 590, 2.0), (e(210), 1710, 580, 2.2)],
           args=dict(ROOM),
           fx=[("callout", s(210), e(210), '"MERA NAAM MEGHA HAI."', 1250, 110, 64, "#F5F5F5")])
    F.shot(211, 211, set="flat304", name="teen-mahine", actors=dict(megha=m, aman=am),
           cam=[(s(211), 1720, 590, 1.9), (e(211), 1720, 580, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(211), e(211), '"MAIN TEEN MAHINE SE YAHIN CHUPI HOON."', 1250, 110, 48, "#F5F5F5")])
    F.shot(212, 212, set="flat304", name="maine-sajaya", actors=dict(megha=m, aman=am),
           cam=[(s(212), 1300, 540, 1.0), (e(212), 1280, 540, 1.12)],
           args=dict(ROOM),
           fx=[("callout", s(212), e(212), '"YAHAN JO DIKHTA HAI, WO MAINE KHUD SAJAYA HAI."', 960, 110, 44, "#F5F5F5")])
    F.shot(213, 213, set="flat304", name="safed-kapda", actors=dict(megha=m, aman=am),
           cam=[(s(213), 1400, 400, 1.8), (e(213), 1400, 380, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(213), e(213), '"SAFED KAPDA."', 400, 300, 66, "#F5F5F5")])
    F.shot(214, 214, set="flat304", name="rone-ki-recording", actors=dict(megha=m, aman=am),
           cam=[(s(214), 1980, 600, 2.0), (e(214), 1990, 590, 2.3)],
           args=dict(ROOM),
           fx=[("callout", s(214), e(214), '"RONE KI RECORDING."', 1050, 150, 60, "#E63946")])
    F.shot(215, 215, set="flat304", name="koi-paas-na-aaye", actors=dict(megha=m, aman=am),
           cam=[(s(215), 1720, 590, 1.9), (e(215), 1710, 580, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(215), e(215), '"TAAKI KOI IS FLAT KE PAAS NA AAYE."', 1250, 110, 50, "#F5F5F5")])
    am.set(s(216), x=AX, pose="talking")
    F.shot(216, 216, set="flat304", name="kyun", actors=dict(megha=m, aman=am),
           cam=[(s(216), 760, 420, 1.9), (e(216), 750, 410, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(216), e(216), '"KYUN?"', 960, 110, 72, "#F5F5F5")])
    m.set(s(217), tears=True)
    F.shot(217, 217, set="flat304", name="aankhen-bhar-aayin", actors=dict(megha=m, aman=am),
           cam=[(s(217), 1720, 550, 2.3), (e(217), 1720, 540, 2.6)],
           args=dict(ROOM),
           fx=[("callout", s(217), e(217), "AANKHEN BHAR AAYIN", 1250, 130, 60, "#C9D6DF")])
    m.set(s(218), emotion="scared")
    F.shot(218, 218, set="flat304", name="koi-dhoond-raha-hai", actors=dict(megha=m, aman=am),
           cam=[(s(218), 1720, 590, 1.9), (e(218), 1710, 580, 2.1)],
           args=dict(ROOM),
           fx=[("pulse", s(218), 2.6, 0.35),
               ("callout", s(218), e(218), '"KYUNKI KOI MUJHE DHOOND RAHA HAI."', 1250, 110, 50, "#E63946")])
    am.set(s(219), pose="idle")
    F.shot(219, 220, set="flat304", name="kaun-vivek", actors=dict(megha=m, aman=am),
           cam=[(s(219), 760, 420, 1.9), (e(220), 750, 410, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(219), e(219), '"KAUN?"', 960, 110, 72, "#F5F5F5"),
               ("callout", s(220), e(220), '"VIVEK?"', 960, 110, 72, "#F5F5F5")])
    F.shot(221, 221, set="flat304", name="sir-hilaya", actors=dict(megha=m, aman=am),
           cam=[(s(221), 1720, 590, 1.9), (e(221), 1710, 580, 2.1)],
           args=dict(ROOM),
           fx=[("callout", s(221), e(221), "SIR HILAYA", 1250, 130, 62, "#C9D6DF")])
    F.shot(222, 222, set="flat304", name="nahi", actors=dict(megha=m, aman=am),
           cam=[(s(222), 1720, 550, 2.2), (e(222), 1720, 540, 2.4)],
           args=dict(ROOM),
           fx=[("callout", s(222), e(222), '"NAHI."', 1250, 110, 72, "#F5F5F5")])
    F.shot(223, 223, set="flat304", name="kaali-bike-wala", actors=dict(megha=m, aman=am),
           cam=[(s(223), 1720, 590, 1.9), (e(223), 1710, 580, 2.1)],
           args=dict(ROOM),
           fx=[("flash", s(223), 0.35, 0.5),
               ("callout", s(223), e(223), '"WO KAALI BIKE WALA RIDER."', 1250, 110, 56, "#F5F5F5")])
    F.shot(224, 224, set="flat304", name="saleem", actors=dict(megha=m, aman=am),
           cam=[(s(224), 1720, 550, 2.3), (e(224), 1720, 540, 2.6)],
           args=dict(ROOM),
           fx=[("shake", s(224), 0.45, 8.0), ("pulse", s(224), 1.2, 0.5),
               ("callout", s(224), e(224), '"SALEEM."', 1250, 110, 76, "#E63946")])
    am.set(s(225), emotion="scared", sweat=True, tremble=1.0)
    F.shot(225, 225, set="flat304", name="dimaag-ghoom-gaya", actors=dict(megha=m, aman=am),
           cam=[(s(225), 760, 420, 1.9), (e(225), 750, 400, 2.2)],
           args=dict(ROOM),
           fx=[("shake", s(225), 1.6, 7.0),
               ("callout", s(225), e(225), "DIMAAG GHOOM GAYA", 960, 110, 60, "#C9D6DF")])

    # 3. the friend ---------------------------------------------------------------------------
    sa = A(F, "saleem", x=1700, y=885, scale=1.3, posture="sitting", pose="arms_folded", emotion="smile")
    sa.set(s(226), x=1700).set(e(226), x=1700)
    am2 = A(F, "aman", x=1150, pose="idle", emotion="smile")
    am2.set(s(226), x=1150).set(e(226), x=1150)
    F.shot(226, 226, set="saleem_room", name="saleem-dost", actors=dict(aman=am2, saleem=sa),
           cam=[(s(226), 1480, 520, 1.45), (e(226), 1500, 500, 1.6)],
           args=dict(night=True),
           fx=[("sepia", 1.0),
               ("callout", s(226), e(226), "SALEEM, SABSE KAREEBI DOST?", 960, 130, 60, "#FFD166")])
    m.set(s(227), pose="reach", emotion="neutral")
    F.shot(227, 227, set="flat304", name="dibba-band", actors=dict(megha=m, aman=am),
           cam=[(s(227), 1560, 740, 2.0), (e(227), 1560, 730, 2.2)],
           args=dict(ROOM, box_open=[(s(227), 0.5), (e(227), 0.0)]),
           fx=[("callout", s(227), e(227), "DIBBA BAND KIYA", 420, 420, 62, "#C9D6DF")])
    m.set(s(228), pose="idle")
    F.shot(228, 228, set="flat304", name="pichle-mahine", actors=dict(megha=m, aman=am),
           cam=[(s(228), 1720, 590, 1.9), (e(228), 1710, 580, 2.1)],
           args=dict(ROOM, box_open=0.0),
           fx=[("callout", s(228), e(228), '"PIHLE MAHINE WO MERA ORDER LEKAR AAYA THA."', 1250, 110, 46, "#F5F5F5")])
    F.shot(229, 229, set="flat304", name="aaj-gate-par", actors=dict(megha=m, aman=am),
           cam=[(s(229), 1720, 590, 1.9), (e(229), 1710, 580, 2.1)],
           args=dict(ROOM, box_open=0.0),
           fx=[("callout", s(229), e(229), '"AAJ WO TUMHARE SAATH GATE PAR KHADA THA."', 1250, 110, 46, "#F5F5F5")])
    F.shot(230, 230, set="flat304", name="isliye-dost-banaya", actors=dict(megha=m, aman=am),
           cam=[(s(230), 1300, 540, 1.2), (e(230), 1280, 530, 1.35)],
           args=dict(ROOM, box_open=0.0),
           fx=[("callout", s(230), e(230), '"USNE TUMHEIN ISLIYE DOST BANAYA."', 480, 110, 46, "#F5F5F5")])
    F.shot(231, 231, set="flat304", name="taaki-bata-sako", actors=dict(megha=m, aman=am),
           cam=[(s(231), 1720, 590, 1.9), (e(231), 1710, 580, 2.1)],
           args=dict(ROOM, box_open=0.0),
           fx=[("pulse", s(231), 2.0, 0.4),
               ("callout", s(231), e(231), '"TAAKI TUM USE BATA SAKO KI MAIN KAHAN HOON."', 1250, 110, 46, "#E63946")])
    am.set(s(232), emotion="scared", sweat=True, tremble=0.6)
    F.shot(232, 232, set="flat304", name="sab-bata-diya", actors=dict(megha=m, aman=am),
           cam=[(s(232), 760, 420, 1.6), (e(232), 760, 400, 2.0)],
           args=dict(ROOM, box_open=0.0),
           fx=[("pulse", s(232), 2.6, 0.5), ("shake", s(232) + 0.3, 0.5, 6.0),
               ("callout", s(232), e(232), "KYA AMAN NE APNE DOST KO SAB BATA DIYA THA?", 960, 110, 44, "#E63946")])
