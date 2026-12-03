# Shadow-Noir (dark 2.5D "Layered Shadow-Noir")

A fifth look for KHULA DARWAZA, selected with `KHULA_STYLE=noir`. It is an **overlay
style**: one story, one timeline, one audio bed, several looks. Storyboards, acting,
timing, lip-sync and sound design are untouched.

```bash
KHULA_STYLE=noir python khula-darwaza/film/render.py all
```

## Palette

| Role | Hex | Used for |
| --- | --- | --- |
| Midnight navy | `#070B14` | plate wash, fog, vignette falloff |
| Charcoal | `#0D0D12` | floor crush, silhouettes |
| Diya amber | `#FF9E3D` | character rim light, lamp bloom, emphasis words |
| Crimson | `#D90429` | horror accents, possessed rim, horror words |

## How each requested element is implemented

**Clean vector layers.** The film is already drawn as Cairo vector paths, so the style
reuses that instead of raster effects: shapes stay resolution-independent and every
element composites as a normal layer.

**3-layer parallax depth**

| Layer | What it is | Implementation |
| --- | --- | --- |
| Foreground | blurred near-black frame — window reveal, peepal canopy, door jamb | `build_foreground()`, box-blurred ×3, drifted on a slower sine than the world |
| Midground | rim-lit characters on the graded plate | amber rim passes in `install_rim_ink()` |
| Background | moody plate, vignette, grain | `grade_background()`, `draw_noir_vignette()`, `draw_grain()` |

The foreground is deliberately confined to the outer band of frame (plus one accent
near a corner). An earlier version let the canopy reach mid-frame and buried the
subject — a depth layer may frame a shot, never hide it.

**Motion.** The slow zoom already exists per shot in the film's camera tracks; noir
adds the rest: drifting fog bands (`draw_fog`), numpy-generated grain that changes every
frame (`draw_grain`), a lamp bloom that breathes with the diya flicker
(`grade_background`), blinking/breathing from the existing rig, and a brief shake on
suspense beats read from the shot's own `shake` fx (`shake_offset`).

**Subtitles.** `draw_caption_strip()` renders bold bottom-centre Hinglish from the same
caption cues the burnt-in track uses: white text on a translucent dark strip, **amber**
for names and story keywords, **crimson** for horror words. The strip auto-shrinks to
fit the safe width. For this style the cutout_ink ASS track is disabled
(`ASS_CAPTIONS` in `render.py`) so the two never stack.

**Characters described by light, not outline.** `_stroke_if_ink` is replaced once, which
re-lights the whole cast: two soft halo passes plus one thin saturated edge. A
possessed or red-eyed beat switches the rim to crimson.

## Performance notes

Everything here is cheap by design, but two things were not, and are worth not
repeating:

* **Grain drawn as shapes** is pathological through a Cairo-style API — one path per
  pixel. 76 s per frame at 960×540. Generating the field with numpy and writing the
  surface once: **0.15 s**.
* **Measuring text with the font's own `size()`** can disagree with the outlines being
  drawn (pygame reported 111 px for a 168 px word here), which overlapped every caption
  word. `text_extents` now measures the outlines it will actually draw.

## Checking it without a GPU

```bash
pip install pygame pillow numpy
SDL_VIDEODRIVER=dummy KHULA_STYLE=noir python tools/render_frame.py 67.72 noir.png --scale 0.5
```
