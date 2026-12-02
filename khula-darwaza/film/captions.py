"""Roman Hinglish captions for the 233 sentences of Part 1 (one entry per sentence, one string per clause)."""
import math
import re

ROMAN = {
    0: ["Aadhi raat ka order tha."],
    1: ["Flat 304."],
    2: ["Saath mein ek line likhi thi."],
    3: ['"Khatkhatana mat.'],
    4: ["Darwaza khula hai."],
    5: ["Baarish ho rahi thi."],
    6: ["Aman ki bike Shanti Niwas ke bahar ruki."],
    7: ["Usne ghadi dekhi."],
    8: ["Raat bahut ho chuki thi."],
    9: ["Gate par chowkidar so raha tha."],
    10: ["Seedhiyan geeli thin."],
    11: ["Upar jaate waqt uske joote chipchipa rahe the."],
    12: ["Teesri manzil."],
    13: ["Darwaza waqai khula tha."],
    14: ["Bas ek chit dikh rahi thi."],
    15: ["Aman ne darwaze ko dheere se dhakka diya."],
    16: ["Andar andhera tha."],
    17: ["Aur andhere mein ek aurat khadi thi."],
    18: ["Safed kurta."],
    19: ["Khule baal."],
    20: ["Woh deewar ki taraf munh kiye khadi thi."],
    21: ["Aman ke haath se bag fisalne laga."],
    22: ["Tabhi woh aurat boli."],
    23: ['"Bag darwaze par rakh do.'],
    24: ["Aman ne bag neeche rakha."],
    25: ["Uski ungliyan kaamp rahi thin."],
    26: ["Aurat ne phir kaha."],
    27: ['"Aur jo dekha,', "kisi ko mat batana."],
    28: ["Aman peeche muda."],
    29: ["Aur seedhiyan utar gaya."],
    30: ["Woh aurat kaun thi?"],
    31: ["Aur darwaza khula kyun tha?"],
    32: ["Agli raat Aman ko neend nahi aayi."],
    33: ["Jab bhi aankhein band karta,", "woh darwaza dikhta."],
    34: ["Woh aurat dikhti."],
    35: ["Subah usne Maa se phone par baat ki."],
    36: ["Maa ne poocha,", '"Kya baat hai,', "beta?"],
    37: ["Aman ne kaha,", '"Kuch nahi,', "Maa."],
    38: ["Shaam ko phir wahi order aaya."],
    39: ["Flat 304."],
    40: ["Is baar Aman ne order chhod diya."],
    41: ["Order Guddu ko mila."],
    42: ["Raat ko Guddu lauta."],
    43: ["Uske chehre par paseena tha."],
    44: ["Aman ne poocha,", '"Kya hua?'],
    45: ["Guddu bola,", '"Bhai,', "us flat mein koi nahi rehta."],
    46: ['"Toone darwaza khatkhataya?'],
    47: ['"Khatkhataya.'],
    48: ['"Aur?'],
    49: ['"Andar se kisi ne darwaza band kar diya.'],
    50: ["Aman ki gardan par paseena aa gaya."],
    51: ["Usne dheere se kaha,", '"Par maine toh use dekha tha.'],
    52: ["Guddu ne bike start ki."],
    53: ['"Wahan teen mahine se taala hai,', "bhai."],
    54: ["Aman chup raha."],
    55: ["Use us raat ki aawaz yaad aayi."],
    56: ['"Bag darwaze par rakh do.'],
    57: ["Woh kisi zinda insaan ki aawaz thi."],
    58: ["Phir us band flat mein kaun khada tha?"],
    59: ["Us din Aman dopahar mein Shanti Niwas gaya."],
    60: ["Chowkidar Ramu Kaka chai pee rahe the."],
    61: ["Aman ne unhe parchi dikhayi."],
    62: ['"Kal raat 304 ka order tha.'],
    63: ["Ramu Kaka ne parchi dekhi."],
    64: ["Phir Aman ki taraf dekha."],
    65: ['"304?'],
    66: ["Woh toh Megha Madam ka flat hai."],
    67: ['"Woh kahan hain?'],
    68: ['"Teen mahine pehle bahar chali gayin.'],
    69: ['"Kahan?'],
    70: ['"Pata nahi.'],
    71: ["Kiraya bhi band hai."],
    72: ["Aman ne kaha,", '"Par raat ko darwaza khula tha.'],
    73: ["Ramu Kaka ne chai ki chuski li."],
    74: ['"Raat ko us flat mein batti nahi jalti,', "beta."],
    75: ["Tabhi peeche se aawaz aayi."],
    76: ['"Koi pareshani hai?'],
    77: ["Woh 302 ka rehne wala Vivek tha."],
    78: ["Usne Aman ko chai pilayi."],
    79: ["Bola,", '"Delivery wale bachche raat ko bahak jaate hain.'],
    80: ["Phir usne Aman ka number maanga."],
    81: ['"Kabhi zaroorat pade toh batana.'],
    82: ["Aman ne number de diya."],
    83: ["Vivek ne number apne phone mein save kiya."],
    84: ["Aur Aman ki taraf dekhkar muskuraya."],
    85: ["Vivek itna madadgaar kyun tha?"],
    86: ["Aur usne number kyun maanga?"],
    87: ["Us raat Aman ne Maa ko phone kiya."],
    88: ["Maa ki tabiyat theek nahi thi."],
    89: ["Usne kaha,", '"Dawai waqt par lena.'],
    90: ["Maa ne hanskar kaha,", '"Le leta hoon,', "beta."],
    91: ["Phone kata."],
    92: ["Tabhi order ki ghanti baji."],
    93: ["Flat 304."],
    94: ["Note mein likha tha."],
    95: ['"Tumhari Maa Bihar mein hai na?'],
    96: ['"Use bolna,', "dawai waqt par le."],
    97: ["Aman ki ungliyan jam gayin."],
    98: ["Usne turant graahak ko call kiya."],
    99: ["Ghanti bajti rahi."],
    100: ["Phir ek aurat ki aawaz aayi."],
    101: ['"Mat aana.'],
    102: ["Line kat gayi."],
    103: ["Aman ne dobara call kiya."],
    104: ["Number band tha."],
    105: ["Usne note dobara padha."],
    106: ["Har shabd saaf tha."],
    107: ["Kisi ne uski Maa ko jaana tha."],
    108: ["Kisi ne uski bimari jaani thi."],
    109: ["Use laga,", "koi uske peeche chal raha hai."],
    110: ["Usne charon taraf dekha."],
    111: ["Sadak khaali thi."],
    112: ["Sirf baarish ki aawaz thi."],
    113: ["Us aurat ko Maa ke baare mein kaise pata chala?"],
    114: ["Aman apne dost Saleem ke paas gaya."],
    115: ["Saleem bhi delivery karta tha."],
    116: ["Woh teen saal se rider tha."],
    117: ["Aman ne poocha,", '"304 mein pehle kaun delivery karta tha?'],
    118: ["Saleem ne thoda socha."],
    119: ['"Balwinder karta tha.'],
    120: ['"Woh kahan hai?'],
    121: ['"Chhodkar chala gaya.'],
    122: ['"Kyun?'],
    123: ['"Kehta tha,', "wahan aurat roti hai."],
    124: ["Saleem ki aankhein kuch dekh rahi thin."],
    125: ["Aman ne poocha,", '"Tu kyun nahi gaya us flat mein?'],
    126: ["Saleem ne kaha,", '"Mera ilaka nahi hai.'],
    127: ["Par uski nazar chura li."],
    128: ["Usne Balwinder ka pata diya."],
    129: ["Shaam ko Aman usse mila."],
    130: ["Balwinder ke haath mein chai thi."],
    131: ["Usne dheere se kaha."],
    132: ['"Woh roti nahi,', "gaati hai."],
    133: ['"Aur darwaza hamesha khula rehta hai.'],
    134: ['"Maine ek raat andar jhaanka.'],
    135: ['"Do pair dikhe.'],
    136: ['"Par woh zameen par nahi the.'],
    137: ["Balwinder ne chai neeche rakh di."],
    138: ["Uske haath kaamp rahe the."],
    139: ["Woh kuch aur kehna chahta tha."],
    140: ["Par ruk gaya."],
    141: ["Woh darwaze ke peeche kya dekh raha tha?"],
    142: ["Agli raat order phir aaya."],
    143: ["Note mein sirf teen shabd the."],
    144: ['"Aaj raat khatkhatana.'],
    145: ["Aman gaya."],
    146: ["Usne darwaza khatkhataya."],
    147: ["Darwaza thoda khula."],
    148: ["Andhere se aawaz aayi."],
    149: ['"Tum wahi rider ho?'],
    150: ["Aman ne kaha,", '"Haan.'],
    151: ['"Kitne logon ko bataya?'],
    152: ['"Kisi ko nahi.'],
    153: ['"Jhooth mat bolo.'],
    154: ['"Tumne Vivek ko bataya hai.'],
    155: ["Aman ka gala sookh gaya."],
    156: ['"Tumhein kaise pata?'],
    157: ['"Kyunki woh yahi chahta hai.'],
    158: ["Darwaza band ho gaya."],
    159: ["Aman ne darwaze par kaan lagaya."],
    160: ["Andar koi chal raha tha."],
    161: ["Halke kadam."],
    162: ["Phir paani ki aawaz aayi."],
    163: ["Jaise kisi ne nal khola ho."],
    164: ["Aman ne darwaza phir khatkhataya."],
    165: ["Koi jawab nahi aaya."],
    166: ["Usne darwaze ki chit se andar jhaanka."],
    167: ["Kamra khaali tha."],
    168: ["Sirf ek safed kapda latka tha."],
    169: ["Woh hil raha tha."],
    170: ["Hawa band thi."],
    171: ["Aman seedhiyon par baith gaya."],
    172: ["Uske ghutnon mein kampan thi."],
    173: ["Vivek kaun hai?"],
    174: ["Aur woh aurat usse kyun darti hai?"],
    175: ["Subah Aman ne Vivek se sawaal kiya."],
    176: ['"304 mein kaun rehta hai?'],
    177: ["Vivek muskuraya."],
    178: ['"Meri patni.'],
    179: ["Aman ne use ghura."],
    180: ["Vivek ne phone mein ek tasveer dikhayi."],
    181: ["Megha kisi aadmi ke saath."],
    182: ['"Woh bimaar hai.'],
    183: ['"Kabhi-kabhi bahar nikal aati hai.'],
    184: ['"Kisi ko batana mat.'],
    185: ["Aman ne kaha,", '"Par maine use dekha hai.'],
    186: ["Vivek ki muskaan thahar gayi."],
    187: ['"Kahan dekha?'],
    188: ['"Darwaze par.'],
    189: ['"Woh bimaar hai,', "maine kaha na."],
    190: ["Vivek ne Aman ke kandhe par haath rakha."],
    191: ["Uski pakad thodi tez thi."],
    192: ['"Raat ko us taraf mat jaana.'],
    193: ["Aman ne Ramu Kaka se poocha."],
    194: ['"Vivek sir ki patni?'],
    195: ["Kaka ne sir hilaya."],
    196: ['"Vivek sir toh kunware hain.'],
    197: ['"Par 304 mein ek aurat zaroor rehti thi.'],
    198: ["Aman ki samajh mein kuch nahi aaya."],
    199: ["Kaka ne chai khatam ki."],
    200: ['"Beta,', "kuch poochna ho toh din mein poochna."],
    201: ['"Raat ko is building mein mat ghoomna.'],
    202: ["Vivek jhooth bol raha tha."],
    203: ["Toh sach kya tha?"],
    204: ["Us raat Aman phir 304 ke saamne khada tha."],
    205: ["Darwaza khula tha."],
    206: ["Andar pehli baar ek chhota diya jal raha tha."],
    207: ["Aurat farsh par baithi thi."],
    208: ["Uske saamne ek lohe ka dibba tha."],
    209: ["Usne Aman ko andar bulaya."],
    210: ['"Mera naam Megha hai.'],
    211: ['"Main teen mahine se isi flat mein chhupi hoon.'],
    212: ['"Yahan jo dikhta hai,', "woh maine khud sajaya hai."],
    213: ['"Safed kapda.'],
    214: ["Rone ki recording."],
    215: ['"Taaki koi is flat ke paas na aaye.'],
    216: ["Aman ne poocha,", '"Kyun?'],
    217: ["Megha ki aankhein bhar aayin."],
    218: ['"Kyunki koi mujhe dhoond raha hai.'],
    219: ['"Kaun?'],
    220: ["Vivek?"],
    221: ["Megha ne sir hilaya."],
    222: ['"Nahi.'],
    223: ['"Woh kaali bike wala rider.'],
    224: ['"Saleem.'],
    225: ["Aman ka dimaag ghoom gaya."],
    226: ["Saleem,", "uska sabse kareebi dost?"],
    227: ["Megha ne dibba band kiya."],
    228: ['"Pichhle mahine woh mera order lekar aaya tha.'],
    229: ['"Aaj woh tumhare saath gate par khada tha.'],
    230: ['"Usne tumhein isliye dost banaya.'],
    231: ['"Taaki tum use bata sako ki main kahan hoon.'],
    232: ["Kya Aman ne apne dost ko sab bata diya tha?"],
}

MAX_WORDS = 6          # words per beat when a clause has to be cut
HARD_MAX = 7           # a beat never exceeds this many words
GROUP_MAX = 6          # neighbouring clauses are merged into one beat only up to this many words


def _n(text):
    return len(text.split())


def _cut(text):
    """Cut a long clause into balanced halves."""
    w = text.split()
    n = max(1, math.ceil(len(w) / MAX_WORDS))
    base, extra = divmod(len(w), n)
    out, i = [], 0
    for k in range(n):
        size = base + (1 if k < extra else 0)
        out.append(" ".join(w[i:i + size]))
        i += size
    return out


def _split_span(parts, t0, t1):
    """Time for beats cut out of one span, proportional to their length."""
    total = sum(len(p) for p in parts)
    out, acc = [], 0
    for p in parts:
        a = t0 + (t1 - t0) * acc / total
        acc += len(p)
        out.append([p, a, t0 + (t1 - t0) * acc / total])
    return out


def sentence_cues(sent, next_start=None):
    """[(text, t0, t1)] in script time for one sentence."""
    clauses = sent["clauses"]
    roman = ROMAN[sent["idx"]]
    assert len(roman) == len(clauses), (sent["idx"], len(roman), len(clauses))
    # 1. clauses longer than HARD_MAX are cut into balanced halves
    units = []
    for r, c in zip(roman, clauses):
        if _n(r) > HARD_MAX:
            units.extend(_split_span(_cut(r), c["start"], c["end"]))
        else:
            units.append([r, c["start"], c["end"]])
    # 2. short neighbouring clauses share a beat
    out = []
    for u in units:
        if out and _n(out[-1][0]) + _n(u[0]) <= GROUP_MAX:
            out[-1][0] += " " + u[0]
            out[-1][2] = u[2]
        else:
            out.append(list(u))
    # 3. a leftover of one or two words is folded into its neighbour
    k = 0
    while k < len(out) and len(out) > 1:
        nk = _n(out[k][0])
        if nk <= 2:
            j = None
            for cand in (k - 1, k + 1):
                if 0 <= cand < len(out):
                    nn = _n(out[cand][0])
                    if (nn >= HARD_MAX) or (nk == 1 and nn + nk <= HARD_MAX):
                        j = cand
                        break
            if j is not None:
                lo, hi = min(j, k), max(j, k)
                if _n(out[hi][0]) >= HARD_MAX:
                    # the neighbour is cut anyway: the short piece joins its first half
                    parts = _split_span(_cut(out[hi][0]), out[hi][1], out[hi][2])
                    parts[0][0] = out[lo][0] + " " + parts[0][0]
                    parts[0][1] = out[lo][1]
                    out[lo:hi + 1] = parts
                else:
                    out[lo][0] = out[lo][0] + " " + out[hi][0]
                    out[lo][2] = out[hi][2]
                    del out[lo + 1:hi + 1]
                k = max(0, lo - 1)
                continue
        k += 1
    # 4. close the gaps between beats so the caption does not flicker
    for i in range(len(out) - 1):
        out[i][2] = out[i + 1][1]
    last = out[-1]
    hold = 0.30 if next_start is None else min(0.30, max(0.0, next_start - 0.04 - last[2]))
    last[2] += hold
    assert all(_n(t) <= HARD_MAX for t, _, _ in out), (sent["idx"], out)
    return [(t, round(a, 3), round(b, 3)) for t, a, b in out]


def build_cues(sentences, speakers=None):
    """Caption beats for the whole film in script time: [{'idx', 'chapter', 'text', 'start', 'end', 'type'}]."""
    cues = []
    for i, sent in enumerate(sentences):
        nxt = sentences[i + 1]["start"] if i + 1 < len(sentences) else None
        spoken = bool(speakers) and sent["idx"] in speakers
        for text, a, b in sentence_cues(sent, nxt):
            kind = "dialogue" if spoken and '"' in text else "narrator"
            cues.append(dict(idx=sent["idx"], chapter=sent["chapter"], text=text, start=a, end=b, type=kind))
    return cues


# 3-colour captions: red for the danger words, gold for the story keywords (helper.js turns *x* / ~x~ into colours).
RED = ("304", "aurat", "darwaza", "Darwaza", "darwaze", "Darwaze", "khatkhatana", "Khatkhatana", "khatkhataya",
       "jhooth", "Jhooth", "dhoond", "Saleem", "Vivek", "Megha", "bimaar", "Bimaar", "roti", "roya")
GOLD = ("Maa", "Bihar", "dawai", "Dawai", "tasveer", "recording", "order", "bike")


def emphasise(text):
    for w in RED:
        text = re.sub(r"\b%s\b" % re.escape(w), "*%s*" % w, text)
    for w in GOLD:
        text = re.sub(r"\b%s\b" % re.escape(w), "~%s~" % w, text)
    return text
