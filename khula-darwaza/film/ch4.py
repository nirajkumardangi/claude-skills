"""Chapter 4 - Maa ka phone aur naya note (sentences 87-113)."""
import inserts as I
import sets as S
from shots_base import A


def build(F):
    s, e, g = F.s, F.e, F.gap
    FL_ST = S.SETS["street"]["floor"]
    phone = dict(skin=F.cast["aman"]["skin"], sleeve=F.cast["aman"]["outfit"])
    note = ["TUMHARI MAA BIHAR MEIN HAI NA?", "USE BOLNA, DAWAI WAQT PAR LE."]

    # 1. the call to Maa -------------------------------------------------------------------------
    am = A(F, "aman", x=1190, y=850, scale=1.2, posture="sitting", pose="holding_phone", prop="phone",
           emotion="neutral")
    am.set(s(87), x=1190).set(e(90), x=1190)
    F.shot(87, 87, set="aman_room", name="call-maa", actors=dict(aman=am),
           cam=[(s(87), 1250, 560, 1.3), (e(87), 1230, 540, 1.5)],
           args=dict(night=True),
           fx=[("callout", s(87), e(87), "RAAT KA PHONE", 480, 230, 62, "#FFD166")])
    maa = A(F, "maa", x=1150, pose="holding_phone", prop="phone", emotion="sad")
    maa.set(s(88), x=1150).set(e(90), x=1150)
    F.shot(88, 88, set="maa_kitchen", name="maa-unwell", actors=dict(maa=maa),
           cam=[(s(88), 1200, 600, 1.4), (e(88), 1180, 580, 1.6)],
           args=dict(night=True),
           fx=[("callout", s(88), e(88), "TABIYAT KHARAB", 480, 300, 60, "#C9D6DF")])
    F.shot(89, 89, set="aman_room", name="dawai", actors=dict(aman=am),
           cam=[(s(89), 1200, 470, 1.8), (e(89), 1210, 460, 1.95)],
           args=dict(night=True),
           fx=[("callout", s(89), e(89), '"DAWAI WAQT PAR LENA"', 480, 200, 60, "#F5F5F5")])
    maa.set(s(90), emotion="smile")
    F.shot(90, 90, set="maa_kitchen", name="maa-laughs", actors=dict(maa=maa),
           cam=[(s(90), 1160, 520, 1.9), (e(90), 1150, 500, 2.1)],
           args=dict(night=True),
           fx=[("callout", s(90), e(90), '"LE LETA HOON, BETA"', 960, 150, 62, "#7CE38B")])
    F.shot(91, 91, insert=I.insert_phone_call, name="call-cut",
           args=dict(state="ended", label="MAA", avatar="MAA", **phone),
           cam=[(s(91), 960, 540, 1.0), (e(91), 960, 520, 1.1)])

    # 2. the order bell: a new note --------------------------------------------------------------
    F.shot(92, 93, insert=I.insert_phone_order, name="order-bell",
           args=dict(lines=note, typed=0.0, size=21, step=44, clock="11:58 PM",
                     flat_pulse=[(s(92), 0.0), (s(93), 1.0), (s(93) + 0.25, 0.0)],
                     ring=[(s(92), 1.0), (e(93), 0.0)],
                     shake=[(s(92), 0.0), (s(92) + 0.4, 1.0), (s(92) + 1.4, 0.0)], **phone),
           cam=[(s(92), 960, 540, 1.0), (s(93), 960, 520, 1.15), (e(93), 960, 500, 1.25)],
           fx=[("pulse", s(93), 1.2, 0.4)])
    F.shot(94, 96, insert=I.insert_phone_order, name="note-typing",
           args=dict(lines=note, typed=[(s(94), 0.0), (e(95), 29.0), (e(96), 999.0)], size=21, step=44,
                     clock="11:58 PM", **phone),
           cam=[(s(94), 960, 600, 1.45), (e(96), 960, 620, 1.7)],
           fx=[("pulse", s(95), 4.0, 0.38)])
    am2 = A(F, "aman", x=1190, y=850, scale=1.2, posture="sitting", pose="holding_phone", prop="phone",
            emotion="scared", tremble=1.0, sweat=True)
    am2.set(s(97), x=1190).set(e(97), x=1190)
    F.shot(97, 97, set="aman_room", name="fingers-frozen", actors=dict(aman=am2),
           cam=[(s(97), 1200, 480, 1.9), (e(97), 1200, 470, 2.2)],
           args=dict(night=True),
           fx=[("shake", s(97), 0.5, 5.0), ("callout", s(97), e(97), "UNGLIYAN JAM GAYIN", 440, 220, 62, "#9CC3E6")])

    # 3. he calls the customer -------------------------------------------------------------------
    F.shot(98, 99, insert=I.insert_phone_call, name="calling",
           args=dict(state="calling", label="FLAT 304", **phone),
           cam=[(s(98), 960, 540, 1.0), (e(99), 960, 500, 1.2)])
    F.shot(100, 101, insert=I.insert_phone_call, name="mat-aana",
           args=dict(state="connected", label="FLAT 304", voice=[(s(100), 0.3), (s(101), 1.0), (e(101), 0.2)],
                     pulse=[(s(101), 0.0), (s(101) + 0.2, 1.0), (e(101), 0.0)], **phone),
           cam=[(s(100), 960, 520, 1.2), (e(101), 960, 470, 1.55)],
           fx=[("callout", s(101), e(101), '"MAT AANA"', 960, 150, 84, "#E63946")])
    F.shot(102, 102, insert=I.insert_phone_call, name="line-cut",
           args=dict(state="ended", label="FLAT 304", **phone),
           cam=[(s(102), 960, 470, 1.55), (e(102), 960, 520, 1.3)])
    F.shot(103, 104, insert=I.insert_phone_call, name="number-off",
           args=dict(state="calling", label="FLAT 304", **phone),
           cam=[(s(103), 960, 540, 1.0), (e(104), 960, 500, 1.25)],
           switch=[(s(104), dict(name="switched-off", args=dict(state="off", label="FLAT 304", **phone),
                                 cam=[(s(104), 960, 500, 1.25), (e(104), 960, 480, 1.45)]))])
    F.shot(105, 106, insert=I.insert_phone_order, name="note-again",
           args=dict(lines=note, typed=999.0, size=21, step=44, clock="11:58 PM", **phone),
           cam=[(s(105), 960, 600, 1.5), (e(106), 960, 625, 1.85)],
           fx=[("pulse", s(106), 1.6, 0.35), ("callout", s(106), e(106), "HAR SHABD SAAF", 1120, 660, 58, "#FFD166")])

    # 4. someone knows about Maa; someone is following -------------------------------------------
    a3 = A(F, "aman", x=1000, pose="holding_phone", prop="phone", emotion="scared", tremble=0.5, sweat=True)
    a3.set(s(107), x=1000, facing="right").set(e(113), x=1000)
    F.shot(107, 107, set="street", name="maa-ko-jaana", actors=dict(aman=a3),
           cam=[(s(107), 1000, 480, 1.8), (e(107), 1010, 470, 1.95)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(107), e(107), "KISI NE MAA KO JAANA", 960, 150, 62, "#E63946")])
    F.shot(108, 108, set="maa_kitchen", name="bimari-jaani",
           actors=dict(maa=A(F, "maa", x=1150, pose="holding_phone", prop="phone", emotion="sad")),
           cam=[(s(108), 1180, 580, 1.6), (e(108), 1160, 560, 1.9)],
           args=dict(night=True),
           fx=[("sepia", 1.0), ("callout", s(108), e(108), "BIMARI BHI JAANI", 480, 190, 64, "#E63946")])
    sh = A(F, "shadow", x=2240, pose="idle", mouth="closed", scale=1.3, cast_shadow=True)
    sh.set(s(109), x=2240, visible=True).set(s(111), visible=False)
    F.shot(109, 109, set="street", name="following", actors=dict(aman=a3, shadow=sh),
           cam=[(s(109), 1500, 620, 1.0), (e(109), 1640, 620, 1.12)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("pulse", s(109), 2.0, 0.3), ("callout", s(109), e(109), "KOI PEECHE CHAL RAHA HAI", 960, 170, 62, "#E63946")])
    a3.set(s(110), facing="left", pose="idle", prop="none").set(s(110) + 0.6, facing="right")
    F.shot(110, 110, set="street", name="looks-around", actors=dict(aman=a3, shadow=sh),
           cam=[(s(110), 1000, 520, 1.6), (e(110), 1000, 500, 1.8)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(110), e(110), "CHAARON TARAF DEKHA", 960, 150, 62, "#C9D6DF")])
    F.shot(111, 111, set="street", name="empty-road", actors=dict(aman=a3, shadow=sh),
           cam=[(s(111), 1500, 620, 1.0), (e(111), 1420, 620, 1.1)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(111), e(111), "SADAK KHALI", 960, 170, 70, "#C9D6DF")])
    F.shot(112, 112, set="street", name="only-rain",
           cam=[(s(112), 2224, 520, 1.5), (e(112), 2224, 600, 1.7)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("callout", s(112), e(112), "SIRF BAARISH KI AAWAZ", 960, 170, 62, "#9CC3E6")])
    a3.set(s(113), tremble=1.0, emotion="scared")
    F.shot(113, 113, set="street", name="kaise-pata-chala", actors=dict(aman=a3),
           cam=[(s(113), 1000, 480, 1.7), (e(113), 1000, 460, 2.1)],
           args=dict(rain=1.0, lamp=1.0),
           fx=[("pulse", s(113), 2.4, 0.45), ("callout", s(113), e(113), "MAA KE BAARE MEIN KAISE PATA CHALA?", 960, 130, 54, "#E63946")])
