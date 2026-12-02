"""Chapter 7 - Vivek ka jhooth, Ramu ka sach (sentences 175-203)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    Y_RAMU = 872
    AX, VX = 1700, 1400

    # 1. next morning: Aman asks Vivek ----------------------------------------------------------
    a = A(F, "aman", x=AX, pose="idle", emotion="neutral", facing="left")
    a.set(s(175), x=AX).set(e(192), x=AX)
    v = A(F, "vivek", x=VX, pose="idle", emotion="smile", facing="right")
    v.set(s(175), x=VX).set(e(189), x=VX)
    F.shot(175, 175, set="gate_day", name="subah", actors=dict(aman=a, vivek=v),
           cam=[(s(175), 1560, 470, 1.3), (e(175), 1550, 450, 1.5)],
           fx=[("callout", s(175), e(175), "AGLI SUBAH", 960, 110, 70, "#FFD166")])
    a.set(s(176), pose="talking")
    F.shot(176, 176, set="gate_day", name="kaun-rehta-hai", actors=dict(aman=a, vivek=v),
           cam=[(s(176), 1700, 425, 1.85), (e(176), 1690, 415, 2.0)],
           fx=[("callout", s(176), e(176), '"304 MEIN KAUN REHTA HAI?"', 960, 110, 58, "#F5F5F5")])
    a.set(s(177), pose="idle")
    F.shot(177, 177, set="gate_day", name="vivek-muskaraya", actors=dict(aman=a, vivek=v),
           cam=[(s(177), 1400, 425, 2.0), (e(177), 1400, 415, 2.2)],
           fx=[("callout", s(177), e(177), "MUSKURAYA", 520, 250, 62, "#C9D6DF")])
    F.shot(178, 178, set="gate_day", name="meri-patni", actors=dict(aman=a, vivek=v),
           cam=[(s(178), 1400, 425, 1.9), (e(178), 1400, 415, 2.1)],
           fx=[("callout", s(178), e(178), '"MERI PATNI."', 960, 110, 72, "#F5F5F5")])
    a.set(s(179), emotion="scared")
    F.shot(179, 179, set="gate_day", name="ghura", actors=dict(aman=a, vivek=v),
           cam=[(s(179), 1700, 420, 2.0), (e(179), 1690, 410, 2.2)],
           fx=[("callout", s(179), e(179), "GHUR KE DEKHA", 960, 110, 62, "#C9D6DF")])
    F.shot(180, 181, insert=I.insert_photo, name="tasveer",
           args=dict(megha=F.cast["megha"], man=F.cast["stranger"],
                     holder=dict(skin=F.cast["vivek"]["skin"], outfit=F.cast["vivek"]["outfit"])),
           cam=[(s(180), 1180, 540, 1.0), (e(181), 1150, 520, 1.1)],
           fx=[("callout", s(180), e(180), "PHONE MEIN TASVEER", 1480, 300, 56, "#FFD166"),
               ("callout", s(181), e(181), "MEGHA KISI AADMI KE SAATH", 1480, 300, 46, "#E63946")])
    v.set(s(182), pose="holding_phone", prop="phone")
    F.shot(182, 182, set="gate_day", name="wo-bimar-hai", actors=dict(aman=a, vivek=v),
           cam=[(s(182), 1400, 425, 1.8), (e(182), 1400, 415, 2.0)],
           fx=[("callout", s(182), e(182), '"WO BIMAR HAI."', 960, 110, 66, "#F5F5F5")])
    F.shot(183, 183, set="gate_day", name="bahar-nikal-aati", actors=dict(aman=a, vivek=v),
           cam=[(s(183), 1400, 425, 1.9), (e(183), 1410, 415, 2.1)],
           fx=[("callout", s(183), e(183), '"KABHI-KABHI BAHAR NIKAL AATI HAI."', 960, 110, 50, "#F5F5F5")])
    F.shot(184, 184, set="gate_day", name="kisi-ko-batana-mat", actors=dict(aman=a, vivek=v),
           cam=[(s(184), 1400, 420, 2.1), (e(184), 1400, 410, 2.3)],
           fx=[("pulse", s(184), 1.6, 0.3),
               ("callout", s(184), e(184), '"KISI KO BATANA MAT."', 960, 110, 60, "#E63946")])
    a.set(s(185), pose="talking", emotion="neutral")
    F.shot(185, 185, set="gate_day", name="maine-use-dekha", actors=dict(aman=a, vivek=v),
           cam=[(s(185), 1700, 425, 1.9), (e(185), 1690, 415, 2.05)],
           fx=[("callout", s(185), e(185), '"PAR MAINE USE DEKHA HAI."', 960, 110, 58, "#F5F5F5")])
    a.set(s(186), pose="idle", emotion="scared")
    v.set(s(186), emotion="neutral", pose="idle", prop="none")
    F.shot(186, 186, set="gate_day", name="muskan-thahar-gayi", actors=dict(aman=a, vivek=v),
           cam=[(s(186), 1400, 420, 2.2), (e(186), 1400, 410, 2.5)],
           fx=[("shake", s(186) + 0.2, 0.4, 5.0),
               ("callout", s(186), e(186), "MUSKAN THAHAR GAYI", 960, 100, 62, "#C9D6DF")])
    F.shot(187, 187, set="gate_day", name="kahan-dekha", actors=dict(aman=a, vivek=v),
           cam=[(s(187), 1400, 425, 1.9), (e(187), 1400, 415, 2.1)],
           fx=[("callout", s(187), e(187), '"KAHAN DEKHA?"', 960, 110, 70, "#F5F5F5")])
    F.shot(188, 188, set="gate_day", name="darwaze-par", actors=dict(aman=a, vivek=v),
           cam=[(s(188), 1700, 425, 1.9), (e(188), 1690, 415, 2.05)],
           fx=[("callout", s(188), e(188), '"DARWAZE PAR."', 960, 110, 66, "#F5F5F5")])
    v.set(s(189), pose="talking")
    v.go(e(189) - 1.1, s(190) + 0.45, 1500)
    F.shot(189, 189, set="gate_day", name="maine-kaha-na", actors=dict(aman=a, vivek=v),
           cam=[(s(189), 1420, 425, 1.9), (e(189), 1470, 420, 2.0)],
           fx=[("callout", s(189), e(189), '"WO BIMAR HAI, MAINE KAHA NA."', 960, 110, 56, "#F5F5F5")])
    v.set(s(190) + 0.45, pose="hand_on_shoulder", emotion="smile")
    F.shot(190, 190, set="gate_day", name="kandhe-par-haath", actors=dict(aman=a, vivek=v),
           cam=[(s(190), 1600, 440, 1.8), (e(190), 1610, 430, 2.0)],
           fx=[("callout", s(190) + 0.5, e(190), "KANDHE PAR HAATH", 960, 100, 62, "#FFD166")])
    F.shot(191, 191, set="gate_day", name="pakad-tez", actors=dict(aman=a, vivek=v),
           cam=[(s(191), 1640, 500, 2.5), (e(191), 1650, 490, 2.8)],
           fx=[("shake", s(191), 1.2, 6.0), ("pulse", s(191), 1.4, 0.3),
               ("callout", s(191), e(191), "PAKAD THODI TEZ", 960, 850, 64, "#E63946")])
    v.set(s(192), emotion="human_villain")
    F.shot(192, 192, set="gate_day", name="raat-ko-mat-jaana", actors=dict(aman=a, vivek=v),
           cam=[(s(192), 1500, 425, 2.0), (e(192), 1500, 415, 2.2)],
           fx=[("pulse", s(192), 2.0, 0.35),
               ("callout", s(192), e(192), '"RAAT KO US TARAF MAT JAANA."', 960, 110, 58, "#E63946")])

    # 2. Ramu Kaka: the truth ------------------------------------------------------------------
    a2 = A(F, "aman", x=AX, pose="idle", emotion="neutral", facing="right")
    a2.set(s(193), x=AX).set(e(201), x=AX)
    r = A(F, "ramu", x=2040, y=Y_RAMU, scale=1.25, posture="sitting", pose="holding_chai", prop="chai",
          emotion="neutral", facing="left")
    r.set(s(193), x=2040).set(e(201), x=2040)
    F.shot(193, 193, set="gate_day", name="ramu-se-poocha", actors=dict(aman=a2, ramu=r),
           cam=[(s(193), 1880, 540, 1.45), (e(193), 1920, 530, 1.6)],
           fx=[("callout", s(193), e(193), "RAMU KAKA SE POOCHA", 1300, 120, 60, "#FFD166")])
    a2.set(s(194), pose="talking")
    F.shot(194, 194, set="gate_day", name="vivek-sir-ki-patni", actors=dict(aman=a2, ramu=r),
           cam=[(s(194), 1700, 425, 1.85), (e(194), 1690, 415, 2.0)],
           fx=[("callout", s(194), e(194), '"VIVEK SIR KI PATNI?"', 960, 110, 62, "#F5F5F5")])
    a2.set(s(195), pose="idle")
    F.shot(195, 195, set="gate_day", name="sir-hilaya", actors=dict(aman=a2, ramu=r),
           cam=[(s(195), 2020, 475, 1.85), (e(195), 2030, 455, 2.0)],
           fx=[("callout", s(195), e(195), "SIR HILAYA", 1400, 130, 64, "#C9D6DF")])
    F.shot(196, 196, set="gate_day", name="kunware-hain", actors=dict(aman=a2, ramu=r),
           cam=[(s(196), 2020, 475, 1.85), (e(196), 2030, 455, 2.0)],
           fx=[("callout", s(196), e(196), '"VIVEK SIR TO KUNWARE HAIN."', 1250, 110, 56, "#F5F5F5")])
    F.shot(197, 197, set="gate_day", name="aurat-rehti-thi", actors=dict(aman=a2, ramu=r),
           cam=[(s(197), 2020, 460, 2.0), (e(197), 2030, 450, 2.2)],
           fx=[("pulse", s(197), 3.0, 0.35),
               ("callout", s(197), e(197), '"PAR 304 MEIN EK AURAT ZAROOR REHTI THI."', 1250, 110, 48, "#E63946")])
    a2.set(s(198), emotion="scared")
    F.shot(198, 198, set="gate_day", name="samajh-nahi-aaya", actors=dict(aman=a2, ramu=r),
           cam=[(s(198), 1700, 425, 1.85), (e(198), 1690, 415, 2.0)],
           fx=[("callout", s(198), e(198), "KUCH SAMAJH NAHI AAYA", 960, 110, 58, "#C9D6DF")])
    r.set(s(199), pose="sip")
    F.shot(199, 199, set="gate_day", name="chai-khatam", actors=dict(aman=a2, ramu=r),
           cam=[(s(199), 2030, 500, 1.9), (e(199), 2040, 490, 2.1)],
           fx=[("callout", s(199), e(199), "CHAI KHATAM KI", 1450, 130, 62, "#FFD166")])
    r.set(s(200), pose="holding_chai", prop="chai")
    F.shot(200, 200, set="gate_day", name="din-mein-poochna", actors=dict(aman=a2, ramu=r),
           cam=[(s(200), 2020, 475, 1.85), (e(200), 2030, 455, 2.0)],
           fx=[("callout", s(200), e(200), '"BETA, DIN MEIN POOCHNA."', 1250, 110, 58, "#F5F5F5")])
    r.set(s(201), emotion="scared")
    F.shot(201, 201, set="gate_day", name="raat-ko-mat-ghoomna", actors=dict(aman=a2, ramu=r),
           cam=[(s(201), 2020, 460, 2.0), (e(201), 2030, 440, 2.3)],
           fx=[("pulse", s(201), 2.4, 0.4),
               ("callout", s(201), e(201), '"RAAT KO IS BUILDING MEIN MAT GHOOMNA."', 1250, 110, 48, "#E63946")])

    # 3. closing question ------------------------------------------------------------------------
    v2 = A(F, "vivek", x=VX, pose="idle", emotion="human_villain", facing="right")
    v2.set(s(202), x=VX).set(e(203), x=VX)
    F.shot(202, 203, set="gate_day", name="vivek-jhooth-bol-raha-tha", actors=dict(vivek=v2),
           cam=[(s(202), 1400, 425, 2.0), (s(203), 1400, 415, 2.3), (e(203), 1400, 405, 2.6)],
           fx=[("pulse", s(202), 4.0, 0.42), ("shake", s(203), 0.5, 5.0),
               ("callout", s(202), e(202), "VIVEK JHOOTH BOL RAHA THA", 960, 110, 62, "#E63946"),
               ("callout", s(203), e(203), "TO SACH KYA THA?", 960, 110, 72, "#E63946")])
