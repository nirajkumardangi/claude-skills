"""Storyboard helpers shared by the chapter files."""
import sets as S
from director import ACTOR_DEFAULTS, Film, Track
from cast import build_cast

# Who speaks each sentence (only quoted dialogue moves a mouth; everything else is the narrator).
SPEAKERS = {
    3: "megha", 4: "megha", 23: "megha", 27: "megha",
    36: "maa", 37: "aman", 44: "aman", 45: "guddu", 46: "aman", 47: "guddu", 48: "aman", 49: "guddu", 51: "aman",
    53: "guddu", 56: "megha",
    62: "aman", 65: "ramu", 66: "ramu", 67: "aman", 68: "ramu", 69: "aman", 70: "ramu", 71: "ramu",
    72: "aman", 74: "ramu", 76: "vivek", 79: "vivek", 81: "vivek",
    89: "aman", 90: "maa", 101: "megha",
    117: "aman", 119: "saleem", 120: "aman", 121: "saleem", 122: "aman", 123: "saleem", 125: "aman",
    126: "saleem", 132: "balwinder", 133: "balwinder", 134: "balwinder", 135: "balwinder", 136: "balwinder",
    149: "megha", 150: "aman", 151: "megha", 152: "aman", 153: "megha", 154: "megha", 156: "aman", 157: "megha",
    176: "aman", 178: "vivek", 182: "vivek", 183: "vivek", 184: "vivek", 185: "aman", 187: "vivek",
    188: "aman", 189: "vivek", 192: "vivek", 194: "aman", 196: "ramu", 197: "ramu", 200: "ramu", 201: "ramu",
    210: "megha", 211: "megha", 212: "megha", 213: "megha", 214: "megha", 215: "megha", 216: "aman",
    218: "megha", 219: "aman", 220: "aman", 222: "megha", 223: "megha", 224: "megha", 228: "megha",
    229: "megha", 230: "megha", 231: "megha",
}

# Sentences that open with narration ("Aman ne poocha, ..."): the mouth moves only from the quoted clause on.
SPEAK_FROM = {36: 1, 37: 1, 44: 1, 45: 1, 51: 1, 72: 1, 79: 1, 89: 1, 90: 1, 117: 1, 125: 1, 126: 1, 150: 1,
              185: 1, 216: 1}


class A(Track):
    """Actor track with storyboard shortcuts."""

    def __init__(self, film, name, **defaults):
        d = dict(ACTOR_DEFAULTS)
        d.update(film.cast[name])
        d.update(defaults)
        super().__init__(d)

    def set(self, t, **kw):
        self.at(t, **kw)
        return self

    def go(self, t0, t1, x, y=None, **kw):
        self.walk(t0, t1, x, y, **kw)
        return self


def build_film(timing_path, lipsync_path, chapters=None):
    cast = build_cast()
    # extras: an unnamed man in Vivek's photo, and a pure silhouette for "someone is watching"
    cast["stranger"] = dict(cast["guddu"], skin="#8D5A3B", outfit="#3A3A44", outfit_accent="#8A8F96",
                            outfit_style="collared_shirt", beard_style="full_beard", mustache_style="none",
                            glasses_style="none", hair_style="parted_male")
    cast["shadow"] = dict(skin="#07080A", hair="#050506", outfit="#07080A", outfit_accent=None,
                          lower_outfit="#050506", outfit_style="plain", beard_style="none",
                          mustache_style="none", glasses_style="none", bindi_color=None,
                          face_shape="oval", body_build="average", hair_style="short_male", blink_offset=0.0)
    F = Film(timing_path, lipsync_path, cast, SPEAKERS, SPEAK_FROM)
    names = chapters or ["ch1", "ch2", "ch3", "ch4", "ch5", "ch6", "ch7", "ch8"]
    for n in names:
        try:
            mod = __import__(n)
        except ImportError:
            continue
        mod.build(F)
    return F
