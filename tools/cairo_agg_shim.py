"""cairo-compatible drawing shim backed by SDL (pygame) + gfxdraw.

Why this exists
---------------
``horror_engine.py`` and ``khula-darwaza/film/*`` are written against the 2D cairo
API. cairo needs native libcairo/libpixman, which is missing on some bare sandboxes,
and pycairo publishes no manylinux wheel. pygame ships SDL2 + a pure-software
rasteriser inside the wheel, runs headless with ``SDL_VIDEODRIVER=dummy``, needs no
system graphics libraries, and -- unlike matplotlib's Agg -- is y-down exactly like
cairo. That makes it possible to reproduce and verify character-rig bugs anywhere.

Scope
-----
Only what the film calls: paths (move/line/cubic/arc/rect/close), fill and stroke
with cairo's ``fill_preserve`` semantics, affine transforms, solid and gradient
sources, nested path clipping, alpha blits of cached surfaces, and text.

Implementation notes
--------------------
* Paths are baked to device space as their points are added, matching cairo, so a
  path built inside save()/scale()/restore() still fills and clips where it was drawn.
* Fills/strokes are flattened to polylines and drawn with ``gfxdraw`` for
  antialiasing; a stroke is emitted as a band polygon, so it stays filled-shape clean
  and the same code path handles both.
* Clipping is a real per-primitive mask multiply: with an active clip each primitive is
  rasterised to a scratch surface, masked by the clip polygon's coverage, and
  composited with ``over``. Nothing is approximated.
* Gradients are rendered to an image by intersecting their colour stops with the clip
  coverage, so radial glows/lamps/vignettes keep their falloff.

This is a development/QA tool. The production render path stays on real cairo
(Kaggle / CI); nothing imports this module by default.
"""

from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
from matplotlib.path import Path as MplPath
import pygame
import pygame.gfxdraw

pygame.init()

FORMAT_ARGB32 = "ARGB32"
FORMAT_RGB24 = "RGB24"
FONT_SLANT_NORMAL = 0
FONT_WEIGHT_NORMAL = 0
FONT_WEIGHT_BOLD = 1

LINE_CAP_BUTT = "butt"
LINE_CAP_ROUND = "round"
LINE_CAP_SQUARE = "projecting"
LINE_JOIN_MITER = "miter"
LINE_JOIN_ROUND = "round"
LINE_JOIN_BEVEL = "bevel"

OPERATOR_OVER = 2
OPERATOR_SOURCE = 1

_TAU = 2.0 * math.pi
CAP_SEGMENTS = 6


class _Transform:
    """Cairo-order affine transform stack (post-multiplied, y-down)."""

    def __init__(self):
        self.m = np.eye(3)

    def copy(self):
        t = _Transform()
        t.m = self.m.copy()
        return t

    def translate(self, tx, ty):
        self.m = self.m @ np.array([[1, 0, tx], [0, 1, ty], [0, 0, 1]], dtype=float)

    def scale(self, sx, sy=None):
        sy = sx if sy is None else sy
        self.m = self.m @ np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], dtype=float)

    def rotate(self, r):
        c, s = math.cos(r), math.sin(r)
        self.m = self.m @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)

    def point(self, x, y):
        v = self.m @ np.array([x, y, 1.0])
        return float(v[0]), float(v[1])

    def scale_factor(self):
        m = self.m
        return math.sqrt(abs(m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0])) or 1.0


class _Gradient:
    def __init__(self, kind, *pts):
        self.kind = kind
        self.pts = pts
        self.stops = []

    def add_color_stop_rgba(self, offset, r, g, b, a=1.0):
        self.stops.append((float(offset), (float(r), float(g), float(b), float(a))))

    def add_color_stop_rgb(self, offset, r, g, b):
        self.add_color_stop_rgba(offset, r, g, b, 1.0)

    def render(self, width, height):
        stops = sorted(self.stops) or [(0.0, (0, 0, 0, 0.0)), (1.0, (0, 0, 0, 0.0))]
        if len(stops) == 1:
            stops = [stops[0], stops[0]]
        ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
        if self.kind == "radial":
            (cx0, cy0), (cx1, cy1), (r0, r1) = self.pts
            u = (np.hypot(xs - cx1, ys - cy1) - r0) / max(r1 - r0, 1e-6)
        else:
            (x0, y0), (x1, y1) = self.pts
            dx, dy = (x1 - x0), (y1 - y0)
            den = dx * dx + dy * dy
            u = ((xs - x0) * dx + (ys - y0) * dy) / den if den > 1e-9 else np.zeros_like(xs)
        u = np.clip(u, 0.0, 1.0)
        out = np.zeros((height, width, 4), dtype=np.float32)
        for (o0, c0), (o1, c1) in zip(stops, stops[1:]):
            lo, hi = min(o0, o1), max(o0, o1)
            sel = (u >= lo) & (u <= hi)
            if not sel.any():
                continue
            f = (u[sel] - o0) / (o1 - o0) if o1 != o0 else np.zeros(int(sel.sum()), dtype=np.float32)
            for i in range(4):
                out[..., i][sel] = c0[i] + (c1[i] - c0[i]) * f
        return out


class LinearGradient(_Gradient):
    def __init__(self, x0, y0, x1, y1):
        super().__init__("linear", (x0, y0), (x1, y1))


class RadialGradient(_Gradient):
    def __init__(self, cx0, cy0, r0, cx1, cy1, r1):
        super().__init__("radial", (cx0, cy0), (cx1, cy1), (r0, r1))


def _to_surface(rgba):
    """Float RGBA (0..1, row 0 = top) -> pygame ARGB surface."""
    arr = np.clip(rgba * 255.0 + 0.5, 0, 255).astype(np.uint8)
    surf = pygame.Surface((arr.shape[1], arr.shape[0]), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(surf)[...] = arr[:, :, :3].transpose(1, 0, 2)
    pygame.surfarray.pixels_alpha(surf)[...] = arr[:, :, 3].transpose(1, 0)
    return surf


def _from_surface(surf):
    arr = np.empty((surf.get_height(), surf.get_width(), 4), dtype=np.float32)
    arr[..., :3] = pygame.surfarray.array3d(surf).transpose(1, 0, 2).astype(np.float32) / 255.0
    arr[..., 3] = pygame.surfarray.array_alpha(surf).transpose(1, 0).astype(np.float32) / 255.0
    return arr


def _over(dst, src):
    sa = src[..., 3:4]
    da = dst[..., 3:4]
    oa = sa + da * (1.0 - sa)
    safe = np.where(oa > 0, oa, 1.0)
    out = np.empty_like(dst)
    out[..., :3] = (src[..., :3] * sa + dst[..., :3] * da * (1.0 - sa)) / safe
    out[..., 3:4] = oa
    return out


class Surface:
    def __init__(self, fmt, width, height):
        self.width = int(width)
        self.height = int(height)
        self._surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._surf.fill((0, 0, 0, 0))
        self._rgba = None      # numpy mirror, invalidated whenever pygame draws

    def _sync(self):
        if self._rgba is None:
            self._rgba = _from_surface(self._surf)
        return self._rgba

    def draw_direct(self, fn, surf_only=False, **kw):
        """Run ``fn(surface)`` straight onto the pygame surface and invalidate the mirror."""
        fn(self._surf, **kw)
        self._rgba = None

    def shadow(self):
        """numpy view for compositing (read-only use)."""
        return self._sync()

    def get_context(self):
        return Context(self)

    def create_context(self):
        return Context(self)

    def flush(self):
        pass

    def set(self, rgba):
        self._rgba = np.array(rgba, dtype=np.float32)
        self._surf = _to_surface(self._rgba)

    def blit_rgba(self, layer):
        """Composite a float RGBA layer over this surface, python-side (no full readback)."""
        base = self._sync()
        out = _over(base, layer)
        self._rgba = out
        self._surf = _to_surface(out)

    def snapshot(self):
        return self._sync().copy() if self._rgba is not None else _from_surface(self._surf)

    def get_data(self):
        arr = np.clip(self.snapshot() * 255.0 + 0.5, 0, 255).astype(np.uint8)
        return arr.tobytes(), self.width * 4

    def write_to_png(self, path):
        arr = np.clip(self.snapshot() * 255.0 + 0.5, 0, 255).astype(np.uint8)
        pygame.image.save(_to_surface(arr.astype(np.float32) / 255.0), path)


def ImageSurface(fmt, width, height):
    return Surface(fmt, width, height)


class Context:
    def __init__(self, surface):
        self.target = surface
        self._t = _Transform()
        self._stack = []
        self._polys = []          # list of (points ndarray, closed)
        self._cur = (0.0, 0.0)
        self._start = (0.0, 0.0)
        self._base = (0.0, 0.0)
        self._r, self._g, self._b, self._a = 0.0, 0.0, 0.0, 1.0
        self._grad = None
        self._line_width = 1.0
        self._cap = LINE_CAP_ROUND
        self._join = LINE_JOIN_ROUND
        self._clips = []          # per clip scope: list of mask arrays
        self._font_size = 14.0
        self._font_name = None

    # ------------------------------------------------------------------ state
    def save(self):
        self._stack.append((self._t.copy(), list(self._clips)))

    def restore(self):
        if self._stack:
            self._t, self._clips = self._stack.pop()

    def translate(self, tx, ty):
        self._t.translate(tx, ty)

    def scale(self, sx, sy=None):
        self._t.scale(sx, sy)

    def rotate(self, r):
        self._t.rotate(r)

    # ------------------------------------------------------------------- path
    def _reset(self):
        self._polys = []
        self._cur = (0.0, 0.0)
        self._start = (0.0, 0.0)

    def new_path(self):
        self._reset()

    def new_sub_path(self):
        pass

    def _pt(self, x, y):
        return self._t.point(x, y)

    def _open_poly(self):
        if not self._polys:
            self._polys.append([[self._pt(*self._cur)], False])

    def move_to(self, x, y):
        self._base = (x, y)
        self._polys.append([[self._pt(x, y)], False])
        self._cur = (x, y)
        self._start = (x, y)

    def line_to(self, x, y):
        if not self._polys:
            return self.move_to(x, y)
        self._polys[-1][0].append(self._pt(x, y))
        self._cur = (x, y)

    def curve_to(self, x1, y1, x2, y2, x3, y3):
        if not self._polys:
            self.move_to(x1, y1)
        x0, y0 = self._cur
        n = 12
        for i in range(1, n + 1):
            t = i / n
            mt = 1.0 - t
            bx = (mt ** 3) * x0 + 3 * (mt ** 2) * t * x1 + 3 * mt * (t ** 2) * x2 + (t ** 3) * x3
            by = (mt ** 3) * y0 + 3 * (mt ** 2) * t * y1 + 3 * mt * (t ** 2) * y2 + (t ** 3) * y3
            self._polys[-1][0].append(self._pt(bx, by))
        self._cur = (x3, y3)

    def rectangle(self, x, y, w, h):
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        self._polys.append([[self._pt(*p) for p in pts], True])
        self._cur = (x, y)
        self._start = (x, y)

    def arc(self, xc, yc, radius, a1, a2):
        sx, sy = xc + radius * math.cos(a1), yc + radius * math.sin(a1)
        if self._polys:
            if math.hypot(self._cur[0] - sx, self._cur[1] - sy) > 1e-6:
                self._polys[-1][0].append(self._pt(sx, sy))
        else:
            self._polys.append([[self._pt(sx, sy)], False])
        sweep = a2 - a1
        n = max(8, int(abs(sweep) / (math.pi / 16)) + 4)
        for i in range(1, n + 1):
            a = a1 + sweep * i / n
            self._polys[-1][0].append(self._pt(xc + radius * math.cos(a), yc + radius * math.sin(a)))
        self._cur = (xc + radius * math.cos(a2), yc + radius * math.sin(a2))

    def close_path(self):
        if self._polys:
            self._polys[-1][1] = True
            self._polys[-1][0].append(self._polys[-1][0][0])
            self._cur = self._start

    def clip(self):
        self._clips.append(self._coverage(fill=True))
        self._reset()

    def clip_preserve(self):
        self._clips.append(self._coverage(fill=True))

    # ----------------------------------------------------------------- paint
    def set_source_rgba(self, r, g, b, a=1.0):
        self._r, self._g, self._b, self._a = r, g, b, a
        self._grad = None

    def set_source_rgb(self, r, g, b):
        self.set_source_rgba(r, g, b, 1.0)

    def set_source(self, grad):
        self._grad = grad

    def set_source_surface(self, surf, x=0, y=0):
        self._grad = ("surface", surf, x, y)

    def set_line_width(self, w):
        self._line_width = w

    def set_line_cap(self, cap):
        self._cap = cap

    def set_line_join(self, join):
        self._join = join

    # ------------------------------------------------------------- operations
    def _draw_full(self, surf, white=False):
        """Draw the current path straight onto ``surf`` without allocating a mask.

        Using the same opaque colour for every opaque primitive is what makes this
        correct: polygon AA fragments in backend_agg are `dst = src*alpha +
        dst*(1-alpha)`, so opaquely re-drawing with the same colour leaves the first
        result untouched, and two antialiased pieces still union seamlessly. The fast
        path is therefore exactly what the mask path computes, minus the mask.
        """
        colour = (255, 255, 255, 255) if white else (
            int(max(0.0, min(1.0, self._r)) * 255),
            int(max(0.0, min(1.0, self._g)) * 255),
            int(max(0.0, min(1.0, self._b)) * 255),
            255,
        )
        for pts, closed in self._polys:
            if len(pts) < 3:
                continue
            poly = [(int(round(p[0])), int(round(p[1]))) for p in pts]
            if len(poly) < 3:
                continue
            pygame.gfxdraw.filled_polygon(surf, poly, colour)
            pygame.gfxdraw.aapolygon(surf, poly, colour)
        # strokes are drawn as bands too, so a wide stroke reads as a shaped form
        return surf

    def _draw_stroke(self, surf, colour):
        width_px = max(1.0, self._line_width * self._t.scale_factor())
        for pts, closed in self._polys:
            if len(pts) < 2 or width_px < 0.8:
                continue
            band = _stroke_band([(p[0], p[1]) for p in pts],
                                width_px / 2.0 + 0.35, closed, self._cap, self._join)
            if len(band) >= 3:
                pygame.gfxdraw.filled_polygon(surf, band, colour)
                pygame.gfxdraw.aapolygon(surf, band, colour)
            line = [(int(round(p[0])), int(round(p[1]))) for p in pts]
            pygame.draw.aalines(surf, colour, closed, line)
        return surf

    def _want_fast_path(self, grad):
        """True when the paint can be drawn directly with no offscreen mask.

        Requires: an opaque solid colour, no active clip, and no soft edge.
        """
        return (not self._clips) and self._a >= 0.999 and not isinstance(grad, (_Gradient, tuple))

    def _coverage(self, fill=True):
        """Rasterise the current path to a coverage alpha array (clipped/soft path)."""
        w, h = self.target.width, self.target.height
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        white = (255, 255, 255, 255)
        if fill:
            self._draw_full(surf, white=True)
        else:
            self._draw_stroke(surf, white)
        return pygame.surfarray.array_alpha(surf).transpose(1, 0).astype(np.float32) / 255.0

    def _rasterise(self, fill=True):
        cov = self._coverage(fill=fill)
        w, h = self.target.width, self.target.height
        out = np.zeros((h, w, 4), dtype=np.float32)
        grad = self._grad
        if isinstance(grad, _Gradient):
            img = grad.render(w, h)
            out[..., :3] = img[..., :3]
            out[..., 3] = img[..., 3] * cov
        elif isinstance(grad, tuple) and grad and grad[0] == "surface":
            src = grad[1].snapshot()
            sh, sw = src.shape[:2]
            out[:min(h, sh), :min(w, sw), :3] = src[:min(h, sh), :min(w, sw), :3]
            out[:min(h, sh), :min(w, sw), 3] = src[:min(h, sh), :min(w, sw), 3]
            out[..., 3] *= cov
        else:
            out[..., 0] = self._r
            out[..., 1] = self._g
            out[..., 2] = self._b
            out[..., 3] = cov
        out[..., 3] *= self._a
        return out

    def _composite(self, layer):
        if self._clips:
            h, w = layer.shape[:2]
            cov = np.ones((h, w), dtype=np.float32)
            for mask in self._clips:
                cov *= mask[:h, :w]
            layer[..., 3] *= cov
        self.target.blit_rgba(layer)

    def _paint_path(self, fill=True):
        if not self._polys:
            return
        if self._want_fast_path(self._grad):
            if fill:
                self.target.draw_direct(self._draw_full, surf_only=True)
            else:
                colour = (int(max(0.0, min(1.0, self._r)) * 255),
                          int(max(0.0, min(1.0, self._g)) * 255),
                          int(max(0.0, min(1.0, self._b)) * 255), 255)
                self.target.draw_direct(lambda surf, white=False: self._draw_stroke(surf, colour))
        else:
            self._composite(self._rasterise(fill=fill))

    def fill(self):
        self._paint_path(fill=True)
        self._reset()

    def fill_preserve(self):
        self._paint_path(fill=True)

    def stroke(self):
        self._paint_path(fill=False)
        self._reset()

    def stroke_preserve(self):
        self._paint_path(fill=False)

    def paint_with_alpha(self, alpha):
        prev = self._a
        self._a = prev * alpha
        self.paint()
        self._a = prev

    def paint(self):
        w, h = self.target.width, self.target.height
        saved = self._polys
        cov = np.ones((h, w), dtype=np.float32)
        for mask in self._clips:
            cov *= mask
        layer = np.zeros((h, w, 4), dtype=np.float32)
        grad = self._grad
        if isinstance(grad, _Gradient):
            img = grad.render(w, h)
            layer[..., :3] = img[..., :3]
            layer[..., 3] = img[..., 3] * cov
        elif isinstance(grad, tuple) and grad and grad[0] == "surface":
            src = grad[1].snapshot()
            sh, sw = min(h, src.shape[0]), min(w, src.shape[1])
            layer[:sh, :sw, :3] = src[:sh, :sw, :3]
            layer[:sh, :sw, 3] = src[:sh, :sw, 3] * cov[:sh, :sw]
        else:
            layer[..., 0], layer[..., 1], layer[..., 2] = self._r, self._g, self._b
            layer[..., 3] = cov
        layer[..., 3] *= self._a
        layer[..., 3] *= self._a
        self.target.blit_rgba(layer)
        self._polys = saved

    # ------------------------------------------------------------------ text
    def select_font_face(self, family="sans", slant=0, weight=0):
        self._font_name = family

    def set_font_size(self, size):
        self._font_size = size

    def _font(self):
        name = None
        try:
            name = pygame.font.match_font((self._font_name or "dejavusans").lower())
        except Exception:
            name = None
        return pygame.font.Font(name, max(6, int(round(self._font_size))))

    def _text_prop(self):
        from matplotlib.font_manager import FontProperties
        font_path = pygame.font.match_font((self._font_name or "dejavusans").lower(), bold=True)
        return FontProperties(fname=font_path) if font_path else FontProperties(weight="bold")

    def _text_outline(self, text):
        """(advance, ascent, descent, vertices, codes) from the outlines we will draw.

        Measuring from the outlines themselves keeps ``text_extents`` and ``show_text``
        in agreement -- pygame's own ``size()`` is computed on a different font
        instance here, and disagreed by 50 %, which overlapped every caption word.
        """
        from matplotlib.textpath import TextPath

        prop = self._text_prop()
        tp = TextPath((0, 0), text or " ", size=self._font_size, prop=prop, usetex=False)
        verts, codes = tp.vertices, tp.codes
        adv = float(verts[:, 0].max()) if len(verts) else 0.0
        if text and text != text.rstrip():          # trailing spaces carry no outline
            adv += self._font_size * 0.32 * (len(text) - len(text.rstrip()))
        ymin = float(verts[:, 1].min()) if len(verts) else 0.0
        ymax = float(verts[:, 1].max()) if len(verts) else 0.0
        return adv, ymax, ymin, verts, codes

    def text_extents(self, text):
        adv, ymax, ymin, _v, _c = self._text_outline(text)
        return (0.0, -ymax, adv, ymax - ymin, adv, self._font_size)

    def _glyph_paths(self, text):
        """Glyph outlines for ``text`` as device-space polylines, upright on screen."""
        adv, _ymax, _ymin, verts, codes = self._text_outline(text)
        polys, cur = [], []
        for (vx, vy), code in zip(verts, codes):
            if code == MplPath.CLOSEPOLY:
                # matplotlib stores a placeholder (0,0) vertex for CLOSEPOLY; appending
                # it would drag the contour to the origin and streak lines across the text.
                continue
            if code == MplPath.MOVETO:
                if len(cur) >= 3:
                    polys.append(cur)
                cur = []
            bx, by = self._base
            # outlines are y-up, the context is y-down: mirror about the baseline
            cur.append(self._pt(bx + float(vx), by - float(vy)))
        if len(cur) >= 3:
            polys.append(cur)
        self._base = (self._base[0] + adv, self._base[1])
        self._cur = self._base
        return polys

    def show_text(self, text):
        for poly in self._glyph_paths(text):
            self._polys = [[poly, True]]
            self._paint_path(fill=True)
        self._polys = []

    def text_path(self, text):
        for poly in self._glyph_paths(text):
            self._polys.append([poly, True])

def _stroke_band(pts, half, closed, cap, join):
    """Polygonal stroke band around a polyline (flattened, device space)."""
    if len(pts) < 2:
        return []
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if closed:
            px, py = pts[(i - 1) % n]
            nx, ny = pts[(i + 1) % n]
            dx, dy = nx - px, ny - py
        else:
            if i == 0:
                dx, dy = pts[1][0] - x, pts[1][1] - y
            elif i == n - 1:
                dx, dy = x - pts[-2][0], y - pts[-2][1]
            else:
                dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1.0
        ox, oy = -dy / ln * half, dx / ln * half
        left.append((x + ox, y + oy))
        right.append((x - ox, y - oy))
    band = left + right[::-1]
    if not closed and cap != LINE_CAP_BUTT:
        x0, y0 = pts[0]
        x1, y1 = pts[-1]
        dx, dy = x0 - pts[1][0], y0 - pts[1][1]
        ln = math.hypot(dx, dy) or 1.0
        ang = math.atan2(dy, dx)
        for i in range(CAP_SEGMENTS + 1):
            a = ang - math.pi / 2 + math.pi * i / CAP_SEGMENTS
            band.append((x0 + half * math.cos(a), y0 + half * math.sin(a)))
        dx, dy = x1 - pts[-2][0], y1 - pts[-2][1]
        ln = math.hypot(dx, dy) or 1.0
        ang = math.atan2(dy, dx)
        for i in range(CAP_SEGMENTS + 1):
            a = ang + math.pi / 2 + math.pi * i / CAP_SEGMENTS
            band.append((x1 + half * math.cos(a), y1 + half * math.sin(a)))
    return [(int(round(x)), int(round(y))) for x, y in band]
