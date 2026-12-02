"""Chapter 3 - Ramu Kaka aur Vivek (sentences 59-86)."""
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL = S.SETS["gate_day"]["floor"]
    Y_RAMU = 872

    # 1. afternoon at the gate ------------------------------------------------------------------
    a = A(F, "aman", x=1180, pose="holding_slip", prop="slip", emotion="neutral")
    a.set(s(59), x=1180).go(s(59), e(59), 1660, pose="holding_slip", end_posture="standing")
    r = A(F, "ramu", x=2040, y=Y_RAMU, scale=1.25, posture="sitting", pose="holding_chai", prop="chai",
          emotion="neutral")
    r.set(s(59), x=2040).set(e(86), x=2040)
    F.shot(59, 59, set="gate_day", name="gate-afternoon", actors=dict(aman=a, ramu=r),
           cam=[(s(59), 1500, 560, 1.0), (e(59), 1620, 580, 1.12)],
           fx=[("callout", s(59), e(59), "DOPAHAR", 1300, 330, 70, "#FFD166")])
    r.set(s(60), pose="sip")
    a.set(s(60), visible=False).set(s(61), visible=True)
    F.shot(60, 60, set="gate_day", name="ramu-chai", actors=dict(aman=a, ramu=r),
           cam=[(s(60), 2010, 640, 1.6), (e(60), 2030, 620, 1.8)],
           fx=[("callout", s(60), e(60), "RAMU KAKA", 560, 220, 66, "#FFD166")])
    a.set(s(61), x=1660, pose="holding_slip", prop="slip")
    F.shot(61, 62, set="gate_day", name="slip", actors=dict(aman=a, ramu=r),
           cam=[(s(61), 1690, 520, 1.7), (e(62), 1700, 500, 1.9)],
           fx=[("callout", s(62), e(62), '"KAL RAAT 304 KA ORDER THA"', 960, 150, 58, "#F5F5F5")])
    r.set(s(63), pose="holding_chai", prop="chai", emotion="neutral")
    F.shot(63, 64, set="gate_day", name="ramu-looks", actors=dict(aman=a, ramu=r),
           cam=[(s(63), 1850, 600, 1.45), (s(64), 1960, 540, 1.8), (e(64), 2000, 520, 1.95)],
           fx=[("callout", s(63), e(63), "SLIP DEKHI", 1400, 200, 60, "#C9D6DF")])
    F.shot(65, 66, set="gate_day", name="megha-madam", actors=dict(aman=a, ramu=r),
           cam=[(s(65), 2020, 520, 1.85), (e(66), 2030, 500, 2.0)],
           fx=[("callout", s(65), e(65), '"304?"', 700, 170, 76, "#FFD166"),
               ("callout", s(66), e(66), '"WO TO MEGHA MADAM KA FLAT HAI"', 960, 150, 56, "#E63946")])
    a.set(s(67), pose="idle", prop="none", emotion="scared")
    F.shot(67, 67, set="gate_day", name="wo-kahan-hain", actors=dict(aman=a, ramu=r),
           cam=[(s(67), 1680, 500, 1.85), (e(67), 1690, 490, 2.0)],
           fx=[("callout", s(67), e(67), '"WO KAHAN HAIN?"', 960, 150, 64, "#F5F5F5")])
    F.shot(68, 68, set="gate_day", name="bahar-chali-gayin", actors=dict(aman=a, ramu=r),
           cam=[(s(68), 2020, 520, 1.85), (e(68), 2030, 500, 2.0)],
           fx=[("callout", s(68), e(68), '"3 MAHINE PEHLE BAHAR CHALI GAYIN"', 1200, 150, 54, "#F5F5F5")])
    F.shot(69, 69, set="gate_day", name="kahan", actors=dict(aman=a, ramu=r),
           cam=[(s(69), 1680, 460, 1.9), (e(69), 1690, 450, 2.05)],
           fx=[("callout", s(69), e(69), '"KAHAN?"', 960, 150, 72, "#F5F5F5")])
    F.shot(70, 71, set="gate_day", name="pata-nahi", actors=dict(aman=a, ramu=r),
           cam=[(s(70), 2020, 520, 1.85), (e(71), 2030, 500, 2.0)],
           fx=[("callout", s(70), e(70), '"PATA NAHI."', 1200, 150, 66, "#F5F5F5"),
               ("callout", s(71), e(71), '"KIRAYA BHI BAND HAI."', 1200, 150, 62, "#FFD166")])
    a.set(s(72), pose="pointing", emotion="scared", tremble=0.4)
    F.shot(72, 72, set="gate_day", name="darwaza-khula-tha", actors=dict(aman=a, ramu=r),
           cam=[(s(72), 1700, 480, 1.75), (e(72), 1710, 470, 1.95)],
           fx=[("callout", s(72), e(72), '"PAR RAAT KO DARWAZA KHULA THA"', 960, 150, 58, "#E63946")])
    r.set(s(73), pose="sip", emotion="neutral")
    a.set(s(73), pose="idle", prop="none", tremble=0.0)
    F.shot(73, 73, set="gate_day", name="ramu-sips", actors=dict(aman=a, ramu=r),
           cam=[(s(73), 2100, 560, 2.0), (e(73), 2110, 545, 2.2)],
           fx=[("callout", s(73), e(73), "CHUSKI", 560, 230, 66, "#FFD166")])
    r.set(s(74), pose="holding_chai", prop="chai")
    F.shot(74, 74, set="gate_day", name="batti-nahi-jalti", actors=dict(aman=a, ramu=r),
           cam=[(s(74), 2020, 520, 1.85), (e(74), 2030, 500, 2.0)],
           fx=[("callout", s(74), e(74), '"RAAT KO US FLAT MEIN BATTI NAHI JALTI, BETA"', 1200, 150, 48, "#F5F5F5")])

    # 2. a voice from behind: Vivek of 302 -------------------------------------------------------
    v = A(F, "vivek", x=1180, pose="idle", emotion="smile")
    v.set(s(75), x=1180).set(e(76), x=1180)
    a.set(s(75), pose="idle", prop="none", facing="right")
    a.set(s(75) + 0.6, facing="left")
    F.shot(75, 75, set="gate_day", name="voice-behind", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(75), 1700, 580, 1.15), (e(75), 1600, 580, 1.2)],
           fx=[("voice", s(75) + 0.2, e(75), 1180, 560, "#7CE38B"),
               ("callout", s(75), e(75), "PEECHE SE AAWAZ", 1300, 420, 62, "#7CE38B")])
    F.shot(76, 76, set="gate_day", name="koi-pareshani", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(76), 1300, 500, 1.7), (e(76), 1260, 490, 1.9)],
           fx=[("callout", s(76), e(76), '"KOI PARESHANI HAI?"', 960, 150, 64, "#7CE38B")])
    v.set(s(77), x=1180).go(s(77), e(77), 1440)
    F.shot(77, 77, set="gate_day", name="vivek-enters", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(77), 1500, 560, 1.35), (e(77), 1560, 560, 1.5)],
           fx=[("callout", s(77), e(77), "VIVEK - FLAT 302", 960, 170, 68, "#FFD166")])
    v.set(s(78), x=1440, pose="holding_chai", prop="chai")
    a.set(s(78), x=1660, facing="left", pose="holding_chai", prop="chai")
    F.shot(78, 78, set="gate_day", name="chai-pilayi", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(78), 1560, 560, 1.6), (e(78), 1550, 550, 1.75)],
           fx=[("callout", s(78), e(78), "CHAI PILAYI", 500, 170, 64, "#FFD166")])
    v.set(s(79), pose="talking", prop="none")
    F.shot(79, 79, set="gate_day", name="bahak-jaate-hain", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(79), 1440, 470, 1.8), (e(79), 1450, 460, 1.95)],
           fx=[("callout", s(79), e(79), '"DELIVERY WALE BACHCHE RAAT KO BAHAK JAATE HAIN"', 960, 130, 48, "#F5F5F5")])
    v.set(s(80), pose="holding_phone", prop="phone")
    F.shot(80, 81, set="gate_day", name="number-maanga", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(80), 1480, 520, 1.7), (e(81), 1460, 500, 1.9)],
           fx=[("callout", s(80), e(80), "NUMBER MAANGA", 960, 150, 64, "#FFD166"),
               ("callout", s(81), e(81), '"KABHI ZAROORAT PADE TO BATANA"', 960, 150, 56, "#F5F5F5")])
    a.set(s(82), pose="holding_phone", prop="phone", emotion="neutral")
    F.shot(82, 82, set="gate_day", name="number-diya", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(82), 1660, 470, 1.85), (e(82), 1650, 460, 2.0)],
           fx=[("callout", s(82), e(82), "NUMBER DE DIYA", 960, 150, 62, "#C9D6DF")])
    F.shot(83, 83, set="gate_day", name="number-save", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(83), 1450, 470, 1.9), (e(83), 1440, 460, 2.1)],
           fx=[("callout", s(83), e(83), "SAVE KIYA", 960, 150, 66, "#FFD166")])
    v.set(s(84), emotion="smile")
    F.shot(84, 84, set="gate_day", name="vivek-smiles", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(84), 1440, 470, 2.2), (e(84), 1440, 460, 2.4)],
           fx=[("callout", s(84), e(84), "MUSKURAYA", 520, 250, 62, "#C9D6DF")])
    v.set(s(85), pose="idle", prop="none", emotion="smile").set(s(86), emotion="human_villain")
    F.shot(85, 86, set="gate_day", name="why-so-helpful", actors=dict(aman=a, ramu=r, vivek=v),
           cam=[(s(85), 1440, 470, 1.8), (s(86), 1440, 460, 2.1), (e(86), 1440, 450, 2.5)],
           fx=[("pulse", s(85), 4.2, 0.42), ("shake", s(86), 0.5, 5.0),
               ("callout", s(85), e(85), "ITNA MADADGAAR KYUN?", 960, 130, 66, "#E63946"),
               ("callout", s(86), e(86), "NUMBER KYUN MAANGA?", 960, 130, 70, "#E63946")])
