"""Style B (lineless flat-vector) art switch for KHULA DARWAZA — now the default.

Style definitions (see manish-the-tech-horror-studio/SKILL.md):
  - Style A (default): full-body 3/4 cutout-ink puppets  -> ink outlines ON
  - Style B (optional): lineless flat-vector art         -> ink outlines OFF

Captions are explicitly NOT part of this switch. The burned-in Roman-Hinglish
captions keep style A (`cutout_ink`, Liberation Serif) by design.

Style B is the DEFAULT. To get the original cutout-ink look back:
    KHULA_STYLE=A python film/render.py all

`compile()` rebinds the film's own shape helpers (rect/poly/circle/ellipse) so every
set, insert and prop loses its ink stroke in one place, and sets the engine's
lineless defaults for puppets, diyas and lanterns.
"""
import os

STYLE = (os.environ.get("KHULA_STYLE") or "B").strip().upper()  # default: Style B
LINELESS = STYLE != "A"


def apply(engine, common):
    """Switch the engine + film drawing helpers into the requested style."""
    # Shadow-Noir is an overlay style: lineless shapes, amber rim-light, atmospheric
    # layers and its own caption strip. See noir.py.
    if STYLE in ("NOIR", "SHADOW-NOIR", "SHADOW_NOIR", "N"):
        import noir
        return noir.apply(engine, common)
    if not LINELESS:
        return "A"
    # 1. Puppets, diyas, lanterns: engine-level cutout ink -> lineless flat vector.
    engine.STYLE_LINELESS = True
    # 2. Sets, inserts and props: strip the ink stroke from the film's shape helpers.
    #    The fill is kept, the dark 0.92-alpha outline is dropped (lw=0 -> new_path()).
    def _rect(ctx, x, y, w, h, fill, lw=3.0, alpha=1.0):
        engine._ink_rect(ctx, x, y, w, h, fill, 0.0, alpha)

    def _poly(ctx, pts, fill, lw=3.0, alpha=1.0):
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgba(*engine.hex_rgba(fill, alpha))
        ctx.fill()
        ctx.new_path()

    def _circle(ctx, x, y, r, fill, lw=3.0, alpha=1.0):
        ctx.arc(x, y, r, 0, common.TAU)
        ctx.set_source_rgba(*engine.hex_rgba(fill, alpha))
        ctx.fill()
        ctx.new_path()

    def _ellipse(ctx, x, y, rx, ry, fill, lw=0.0, alpha=1.0):
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1.0, 0, common.TAU)
        ctx.restore()
        ctx.set_source_rgba(*engine.hex_rgba(fill, alpha))
        ctx.fill()
        ctx.new_path()

    common.rect = _rect
    common.poly = _poly
    common.circle = _circle
    common.ellipse = _ellipse

    # 3. Modules that did `from common import rect` at import time keep the old inked
    #    function object, so rebind those names as well.
    import sys
    mapping = {"rect": _rect, "poly": _poly, "circle": _circle, "ellipse": _ellipse}
    for module in list(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if not path or "khula-darwaza" not in path.replace(os.sep, "/"):
            continue
        for fn_name, fn in mapping.items():
            if hasattr(module, fn_name):
                setattr(module, fn_name, fn)
    return "B"
