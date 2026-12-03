# Character rig — reference study and defect fixes

## The reference

**पाँचवीं रोटी — "Paanchvi Roti MAT KHANA"**, Anuj Sharma / StoryTimeByAnuj
(`https://www.youtube.com/watch?v=-5Edtjszo1c`, 14:29, uploaded 2026‑11‑23).

> Note for future sessions: YouTube video bytes cannot be fetched from this sandbox
> (`release-assets.githubusercontent.com` and `youtube.com` are blocked; only
> `github.com`, `codeload`, `api.github.com`, `pypi.org`, `files.pythonhosted.org`
> resolve). The page itself is readable through the page fetcher, which yields the
> title, description, chapter list and full transcript, and the thumbnails come
> through image search. That is enough for style analysis; frame-accurate study of
> the moving animation is not possible here.

What the reference actually looks like, from its thumbnails:

| Trait | Reference | What we had |
| --- | --- | --- |
| Contour | heavy dark outline on heads/limbs, thin or no outline inside the face | no outline at all (Style B) |
| Face | large head, huge eyes with big white sclera, strong brow, wide mouth | small eyes relative to head, flat brows |
| Body | short neck, narrow chest, limbs thick at shoulder and tapering | long thin neck, wide barrel torso |
| Shading | flat fills + one hard shadow tone | soft gradients |
| Horror beats | close-up extreme faces, red/black split, fangs, glowing eyes | distant full-body staging |

The reference's *look* is therefore closer to Style A (cutout ink) than to the
fully lineless Style B. Lineless is still what was asked for, but lineless needs
the forms to separate on value alone — which is exactly where the rig was failing.

## Defects found in the characters

All four were confirmed against the shipped Style B render
(`khula-darwaza-preview/khula-darwaza-part1-styleB-960p.mp4`, 67.72 s), not just
against test renders.

1. **Hands floating in front of the chest, connected to nothing.**
   The rest pose sent *both* arms forward (`back_u = +18`, `front_u = +12`). The far
   arm is drawn behind the torso, so the torso fill covered the sleeve and only the
   band of fingertips survived — a hand growing out of the t‑shirt. Fixed by hanging
   the rest pose back and down (`-9/-13`, `-13/-16`), the way an arm actually hangs.

2. **A hand hanging off the body with no arm.**
   The far sleeve was `shade(outfit, 0.84)` — the same blue as the torso, 16 % darker.
   With no ink contour it disappeared completely. Fixed: the far sleeve is now
   `0.70` of the outfit colour with a soft lit rim (`0.55` alpha) along its outer
   edge, so the limb reads as a separate form in lineless style.

3. **Shoulder not attached.**
   The upper-arm shape started at the shoulder pivot with a splayed top edge and no
   deltoid mass, so at rest the arm looked stuck on beside the body. Fixed by rooting
   the arm on the joint: a deltoid disc at the pivot plus an 11 px drift down the
   joint axis, so the arm always buries under the torso/cuff.

4. **Seam ring at every knee.**
   The "seamless knee cap" patch sat under the shin's own stroke. It is now
   fill-only, `new_path()` first, and 4 % larger than the shin top.

Sleeves were also widened 14–17 % so the arm bone can never poke through the torso
where the front arm crosses the body.

## Verifying this without cairo

`tools/cairo_agg_shim.py` implements the slice of the cairo API the film uses on top
of pygame's SDL software rasteriser (y-down like cairo, no system graphics libraries,
pure Python wheel). With it the *real* engine renders headless anywhere:

```bash
pip install pygame pillow numpy
SDL_VIDEODRIVER=dummy python tools/render_frame.py 67.72 out.png
```

It matched the real cairo render's defects exactly before the fix, which is what made
this diagnosable on a machine with no libcairo. The production render path is
unchanged — Kaggle still uses real cairo.
