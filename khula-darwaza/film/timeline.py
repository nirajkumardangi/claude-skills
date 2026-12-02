"""Video timeline: title card, eight chapters of voiceover, 3-second chapter cards, end card."""
import bisect

TITLE_DUR = 3.0
CARD_DUR = 3.0
END_DUR = 5.0
TAIL = 0.35          # breathing room after the last word of a chapter before its card

CARD_TEXT = [
    ("अध्याय 1 समाप्त", "वो औरत कौन थी?", "अध्याय 2"),
    ("अध्याय 2 समाप्त", "बंद फ़्लैट में कौन खड़ा था?", "अध्याय 3"),
    ("अध्याय 3 समाप्त", "विवेक इतना मददगार क्यों था?", "अध्याय 4"),
    ("अध्याय 4 समाप्त", "उसे माँ के बारे में कैसे पता चला?", "अध्याय 5"),
    ("अध्याय 5 समाप्त", "दरवाज़े के पीछे क्या था?", "अध्याय 6"),
    ("अध्याय 6 समाप्त", "वो औरत विवेक से क्यों डरती है?", "अध्याय 7"),
    ("अध्याय 7 समाप्त", "विवेक झूठ बोल रहा था!", "अध्याय 8"),
    ("भाग 1 समाप्त", "पर कहानी यहीं नहीं रुकती...", "भाग 2 जल्द..."),
]


def tail(chapters, k):
    """Breathing room after the last word of chapter k (never past the next chapter's first word)."""
    if k >= len(chapters) - 1:
        return TAIL
    return min(TAIL, max(0.0, chapters[k + 1][0] - chapters[k][1]))


def build(sentences):
    """Return the mapping between script (audio) time and video time."""
    chapters = {}
    for s in sentences:
        c = s["chapter"]
        a, b = chapters.get(c, (s["start"], s["end"]))
        chapters[c] = (min(a, s["start"]), max(b, s["end"]))
    n = len(chapters)
    offsets, cards, spans = {}, [], {}
    offsets[0] = TITLE_DUR
    for k in range(n):
        cs, ce = chapters[k]
        card_start = offsets[k] + ce + tail(chapters, k)
        card_end = card_start + (END_DUR if k == n - 1 else CARD_DUR)
        cards.append((card_start, card_end, k))
        spans[k] = (offsets[k] + cs, card_start)
        if k < n - 1:
            offsets[k + 1] = card_end - chapters[k + 1][0]
    total = cards[-1][1]
    span_starts = [spans[k][0] for k in range(n)]
    return dict(chapters=chapters, offsets=offsets, cards=cards, spans=spans, total=total,
                span_starts=span_starts, n=n)


def chapter_of(tl, T):
    """Chapter index whose video span contains T (None inside title/cards)."""
    k = bisect.bisect_right(tl["span_starts"], T + 1e-9) - 1
    if k < 0:
        return None
    if T >= tl["spans"][k][1]:
        return None
    return k


def card_of(tl, T):
    for a, b, k in tl["cards"]:
        if a <= T < b:
            return k, (T - a) / (b - a)
    return None


def script_time(tl, T):
    k = chapter_of(tl, T)
    if k is None:
        return None
    return T - tl["offsets"][k]


def video_time(tl, t, chapter):
    return t + tl["offsets"][chapter]


def chunk_bounds(tl):
    """Render chunks: chunk k = chapter k plus the card that follows it (chunk 0 also has the title)."""
    out = []
    for k in range(tl["n"]):
        v0 = 0.0 if k == 0 else tl["spans"][k][0]
        v1 = tl["cards"][k][1]
        out.append((v0, v1))
    return out
