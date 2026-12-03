#!/usr/bin/env python3
"""Render a single film frame with the cairo-compatible shim, no cairo required.

Usage:
    python tools/render_frame.py <seconds> <out.png> [--scale N]

Requires only pygame, pillow and numpy. SDL runs in dummy video mode, so this works
headless on a machine with no system graphics libraries. Use it to reproduce and
verify character-rig defects quickly (one 1080p frame takes a few seconds) instead
of rendering a part to inspect an arm.

This is a development/QA entry point; Kaggle and CI still render with real cairo.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path[:0] = [os.path.join(ROOT, "khula-darwaza", "film"),
                os.path.join(ROOT, "manish-the-tech-horror-studio", "scripts")]

import cairo_agg_shim as cairo  # noqa: E402

# The engine does `import cairocffi as cairo` first and falls back to `import cairo`.
sys.modules["cairocffi"] = None
sys.modules["cairo"] = cairo

os.environ.setdefault("KHULA_CAPTIONS", "1")


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    t = float(argv[1])
    out = argv[2]
    width, height = 1920, 1080
    if "--scale" in argv:
        s = float(argv[argv.index("--scale") + 1])
        width, height = int(width * s), int(height * s)

    import shots_base

    film = shots_base.build_film(os.path.join(ROOT, "khula-darwaza", "timing.json"),
                                 os.path.join(ROOT, "khula-darwaza", "lipsync.json"))
    film.finalize()

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = surf.get_context()
    if (width, height) != (1920, 1080):
        ctx.scale(width / 1920.0, height / 1080.0)
    film.render_script(ctx, t)
    surf.write_to_png(out)
    print("wrote %s (t=%.2fs, %dx%d)" % (out, t, width, height))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
