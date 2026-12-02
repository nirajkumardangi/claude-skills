"""Chapter 5 - Saleem aur Balwinder (sentences 114-141)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_SAL, FL_STALL = S.SETS["saleem_room"]["floor"], S.SETS["teastall"]["floor"]

    # 1. Saleem's room ---------------------------------------------------------------------------
    am = A(F, "aman", x=760, pose="idle", emotion="scared")
    am.set(s(114), x=760).go(s(114), e(114), 1150)
    sa = A(F, "saleem", x=1700, y=885, scale=1.3, posture="sitting", pose="arms_folded", emotion="neutral")
    sa.set(s(114), x=1700).set(e(128), x=1700)
    F.shot(114, 114, set="saleem_room", name="saleem-room", actors=dict(aman=am, saleem=sa),
           cam=[(s(114), 1250, 600, 1.15), (e(114), 1380, 600, 1.3)],
           args=dict(night=True),
           fx=[("callout", s(114), e(114), "DOOST SALEEM", 620, 200, 64, "#FFD166")])
    F.shot(115, 116, set="saleem_room", name="saleem-rider", actors=dict(aman=am, saleem=sa),
           cam=[(s(115), 1660, 520, 1.7), (e(116), 1680, 500, 1.9)],
           args=dict(night=True),
           fx=[("callout", s(116), e(116), "3 SAAL SE RIDER", 960, 140, 66, "#FFD166")])
    am.set(s(117), x=1150, pose="pointing")
    F.shot(117, 117, set="saleem_room", name="kaun-karta-tha", actors=dict(aman=am, saleem=sa),
           cam=[(s(117), 1170, 470, 1.8), (e(117), 1160, 460, 1.95)],
           args=dict(night=True),
           fx=[("callout", s(117), e(117), '"304 MEIN PEHLE KAUN DELIVERY KARTA THA?"', 960, 130, 50, "#F5F5F5")])
    sa.set(s(118), facing="right", pose="idle").set(s(119), facing="left", pose="talking")
    am.set(s(118), pose="idle")
    F.shot(118, 119, set="saleem_room", name="balwinder", actors=dict(aman=am, saleem=sa),
           cam=[(s(118), 1680, 500, 1.85), (e(119), 1690, 490, 2.0)],
           args=dict(night=True),
           fx=[("callout", s(118), e(118), "SOCHA", 600, 200, 62, "#C9D6DF"),
               ("callout", s(119), e(119), '"BALWINDER KARTA THA."', 960, 140, 64, "#F5F5F5")])
    am.set(s(120), pose="idle")
    F.shot(120, 120, set="saleem_room", name="wo-kahan-hai", actors=dict(aman=am, saleem=sa),
           cam=[(s(120), 1160, 470, 1.85), (e(120), 1150, 460, 2.0)],
           args=dict(night=True),
           fx=[("callout", s(120), e(120), '"WO KAHAN HAI?"', 960, 140, 66, "#F5F5F5")])
    F.shot(121, 121, set="saleem_room", name="chhodkar-chala-gaya", actors=dict(aman=am, saleem=sa),
           cam=[(s(121), 1680, 500, 1.85), (e(121), 1690, 490, 2.0)],
           args=dict(night=True),
           fx=[("callout", s(121), e(121), '"CHHODKAR CHALA GAYA."', 960, 140, 62, "#F5F5F5")])
    F.shot(122, 122, set="saleem_room", name="kyun", actors=dict(aman=am, saleem=sa),
           cam=[(s(122), 1160, 470, 1.9), (e(122), 1150, 460, 2.05)],
           args=dict(night=True),
           fx=[("callout", s(122), e(122), '"KYUN?"', 960, 140, 72, "#F5F5F5")])
    sa.set(s(123), emotion="scared")
    F.shot(123, 123, set="saleem_room", name="aurat-roti-hai", actors=dict(aman=am, saleem=sa),
           cam=[(s(123), 1680, 500, 1.85), (e(123), 1690, 480, 2.1)],
           args=dict(night=True),
           fx=[("pulse", s(123), 2.6, 0.4),
               ("callout", s(123), e(123), '"KEHTA THA, WAHAN AURAT ROTI HAI."', 960, 140, 56, "#E63946")])
    F.shot(124, 124, set="saleem_room", name="saleem-eyes", actors=dict(aman=am, saleem=sa),
           cam=[(s(124), 1710, 430, 2.5), (e(124), 1710, 420, 2.8)],
           args=dict(night=True),
           fx=[("callout", s(124), e(124), "AANKHEN KUCH DEKH RAHI THIN", 960, 130, 56, "#C9D6DF")])
    am.set(s(125), pose="pointing", emotion="scared")
    F.shot(125, 125, set="saleem_room", name="tu-kyun-nahi-gaya", actors=dict(aman=am, saleem=sa),
           cam=[(s(125), 1170, 470, 1.8), (e(125), 1160, 460, 1.95)],
           args=dict(night=True),
           fx=[("callout", s(125), e(125), '"TU KYUN NAHI GAYA US FLAT MEIN?"', 960, 130, 56, "#F5F5F5")])
    sa.set(s(126), emotion="neutral", pose="idle")
    am.set(s(126), pose="idle")
    F.shot(126, 126, set="saleem_room", name="mera-ilaka", actors=dict(aman=am, saleem=sa),
           cam=[(s(126), 1680, 500, 1.85), (e(126), 1690, 490, 2.0)],
           args=dict(night=True),
           fx=[("callout", s(126), e(126), '"MERA ILAKA NAHI HAI."', 960, 140, 62, "#F5F5F5")])
    sa.set(s(127), facing="right")
    F.shot(127, 127, set="saleem_room", name="nazar-chura-li", actors=dict(aman=am, saleem=sa),
           cam=[(s(127), 1680, 500, 1.9), (e(127), 1700, 490, 2.1)],
           args=dict(night=True),
           fx=[("callout", s(127), e(127), "NAZAR CHURA LI", 960, 140, 64, "#E63946")])
    sa.set(s(128), facing="left", pose="holding_slip", prop="slip")
    am.set(s(128), pose="holding_slip", prop="slip", emotion="neutral")
    F.shot(128, 128, set="saleem_room", name="pata-diya", actors=dict(aman=am, saleem=sa),
           cam=[(s(128), 1420, 560, 1.5), (e(128), 1410, 550, 1.65)],
           args=dict(night=True),
           fx=[("callout", s(128), e(128), "BALWINDER KA PATA", 960, 130, 62, "#FFD166")])

    # 2. evening at the tea stall: Balwinder ------------------------------------------------------
    am2 = A(F, "aman", x=1300, pose="holding_slip", prop="slip", emotion="neutral")
    am2.set(s(129), x=1300, facing="left").go(s(129), e(129), 1180, facing="left", pose="holding_slip")
    bw = A(F, "balwinder", x=820, y=888, scale=1.3, posture="sitting", pose="holding_chai", prop="chai",
           emotion="neutral")
    bw.set(s(129), x=820).set(e(140), x=820)
    F.shot(129, 129, set="teastall", name="teastall", actors=dict(aman=am2, balwinder=bw),
           cam=[(s(129), 1100, 600, 1.2), (e(129), 1040, 600, 1.35)],
           fx=[("callout", s(129), e(129), "SHAAM", 400, 200, 70, "#FFD166")])
    F.shot(130, 130, set="teastall", name="chai-haath-mein", actors=dict(aman=am2, balwinder=bw),
           cam=[(s(130), 840, 560, 1.8), (e(130), 830, 540, 2.0)],
           fx=[("callout", s(130), e(130), "BALWINDER", 450, 180, 66, "#FFD166")])
    F.shot(131, 133, set="teastall", name="gaati-hai", actors=dict(aman=am2, balwinder=bw),
           cam=[(s(131), 830, 540, 1.9), (s(132), 820, 520, 2.1), (e(133), 830, 500, 2.3)],
           fx=[("pulse", s(132), 5.0, 0.3),
               ("callout", s(132), e(132), '"WO ROTI NAHI, GAATI HAI."', 960, 130, 62, "#E63946"),
               ("callout", s(133), e(133), '"AUR DARWAZA HAMESHA KHULA REHTA HAI."', 960, 130, 52, "#F5F5F5")])
    F.shot(134, 134, set="corridor", name="andar-jhaanka",
           cam=[(s(134), 1620, 560, 1.5), (e(134), 1600, 540, 1.9)],
           args=dict(door_open=[(s(134), 0.35), (e(134), 0.7)], peek=1.0, figure=0.0),
           fx=[("sepia", 1.0), ("callout", s(134), e(134), "EK RAAT ANDAR JHAANKA", 1300, 250, 60, "#C9D6DF")])
    F.shot(135, 136, insert=I.insert_feet, name="do-paar",
           args=dict(reveal=[(s(135), 0.0), (e(135), 1.0)], sway=1.0),
           cam=[(s(135), 960, 540, 1.0), (s(136), 960, 700, 1.25), (e(136), 960, 760, 1.5)],
           fx=[("sepia", 0.8), ("pulse", s(136), 1.8, 0.4),
               ("callout", s(135), e(135), "DO PAAR DIKHE", 960, 160, 70, "#E63946"),
               ("callout", s(136), e(136), "ZAMEEN PAR NAHI THE", 960, 160, 66, "#E63946")])
    bw.set(s(137), pose="idle", prop="none", emotion="scared")
    am2.set(s(137), pose="idle", prop="none", emotion="scared")
    F.shot(137, 137, set="teastall", name="chai-neeche", actors=dict(aman=am2, balwinder=bw),
           props=[dict(type="glass", x=930, y=722, scale=1.0)],
           cam=[(s(137), 900, 620, 1.7), (e(137), 890, 610, 1.85)],
           fx=[("callout", s(137), e(137), "CHAI NEECHE RAKH DI", 330, 230, 56, "#C9D6DF")])
    bw.set(s(138), tremble=1.0)
    F.shot(138, 138, set="teastall", name="haath-kaampe", actors=dict(aman=am2, balwinder=bw),
           props=[dict(type="glass", x=930, y=722, scale=1.0)],
           cam=[(s(138), 850, 600, 2.1), (e(138), 840, 590, 2.3)],
           fx=[("callout", s(138), e(138), "HAATH KAAMP RAHE THE", 380, 250, 56, "#9CC3E6")])
    bw.set(s(139), mouth="half")
    F.shot(139, 139, set="teastall", name="aur-kahna-chahta-tha", actors=dict(aman=am2, balwinder=bw),
           cam=[(s(139), 830, 500, 2.0), (e(139), 820, 490, 2.2)],
           fx=[("callout", s(139), e(139), "KUCH AUR KEHNA CHAHA", 960, 130, 60, "#C9D6DF")])
    bw.set(s(140), mouth="closed", facing="left", tremble=0.5)
    F.shot(140, 140, set="teastall", name="ruk-gaya", actors=dict(aman=am2, balwinder=bw),
           cam=[(s(140), 840, 500, 2.1), (e(140), 850, 490, 2.3)],
           fx=[("callout", s(140), e(140), "PAR RUK GAYA", 960, 130, 64, "#E63946")])
    F.shot(141, 141, set="corridor", name="peeche-kya-tha",
           cam=[(s(141), 1640, 560, 1.4), (e(141), 1600, 520, 2.0)],
           args=dict(door_open=[(s(141), 0.3), (e(141), 0.55)], peek=1.0, figure=0.0,
                     light=[(s(141), 1.0), (s(141) + 0.3, 0.3), (s(141) + 0.4, 1.0), (s(141) + 0.6, 0.2)]),
           fx=[("pulse", s(141), 1.6, 0.5),
               ("callout", s(141), e(141), "DARWAZE KE PEECHE KYA THA?", 1300, 250, 60, "#E63946")])
