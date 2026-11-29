# 11 — Faders and sliders

## 1. The studio fader (static art + one moving cap)

**Why it's easy:** unlike a knob, a fader's cap **translates**, it doesn't rotate. The light on it barely changes along the travel, so **one render of the cap** moved in CSS looks right.

**Blender, step by step:**
1. **Track:** a long, thin slot boolean-cut into a panel (dark inside), with printed dB ticks as HTML later.
2. **Cap:** a pro console's long-throw cap, as in FL Studio's mixer: **light gray, narrow across the slot and long along it** (`0.22 × 0.46` units, owner 2026-10-06). Its side profile is a saddle, high at both ends where the fingers rest and scooped toward the middle, run across the slot as a mesh. Each rest is six **flat** facets with a fine notch between them, and an index groove sits at the centre with a white line in it (a tiny emissive box). Shade it flat: the facets take the light at their own angles, and that draws a real cap's bands. Material: a gray satin polymer (Roughness 0.42) under a thin lacquer (Coat 0.6, Coat Roughness 0.12), finely brushed across. Two long, thin strip lights over the console, set to *Diffuse off*, put a bright band on a ridge of each rest. `blender/fader.py` does all of this, and the plate is long enough that the screws clear the cap at both ends.
3. Camera: top-down orthographic. Render **the panel + track** (cap hidden) and **the cap alone** (Film Transparent, and hide the panel from the camera so the cap keeps its shadow on nothing).
4. Also render a **shadow-only** layer: the panel as a shadow catcher, cap visible to shadows only (Ray Visibility → Camera off). Move this layer with the cap too.

**UI:**
```tsx
// value 0..1 -> y along the track (top = 1)
const y = trackTop + (1 - value) * trackLength;
capEl.style.transform = `translate(${x}px, ${y}px)`;
shadowEl.style.transform = `translate(${x + 4}px, ${y + 6}px)`;
```
Drag vertically. Map the dB law in Rust (`FloatRange::Skewed`), and keep the UI 0–1 normalized.

## 1b. The knob: dark graphite, one green pointer (owner, 2026-10-31)

The hardware set's knob, in every Freally app (TASK-387D). The owner pointed at a commercial plugin's knobs and said *"they have to be as good as these"*. This is an original knob in that style, never that plugin's artwork, shape, logo or name. His answers:

- the pointer is **Freally green in every app**;
- a **thin value arc stays**, drawn by the page in `--color-primary-ink`, quiet (2 of the knob's 48 units);
- **the same dark knob in both themes**, like real hardware on a light panel;
- **rendered once here**, then synced into every app.

`blender/fader.py --only knob` renders it (about 5 s on a CPU: 64 samples, denoised):

1. **Body:** one lathed solid, 2.24 units across in a 2.8-unit frame (`bodyShare` 0.8). A face domed 0.07 whose slope dies to nothing at its rim, a 0.085 quarter-round top edge, a straight wall. No knurl, no brushing, no chrome.
2. **Materials:** the edge is a near-black graphite satin (Base ≈ 0.012 linear, Roughness 0.36); the face is a shade lighter and softer (≈ 0.025, Roughness 0.58). A fine bead-blast noise in the bump keeps the dark gradient from banding. The pointer is pure emission in the accent (`#79d920`), so it renders as the accent itself.
3. **Lights, the knob's own studio (never the variant's):**
   - a softbox high and a little behind: the face's sheen, brightest toward the top, and the contact shadow. It never covers the zenith, so the edge isn't ringed all round;
   - a long, thin strip low behind, seen only by glossy rays: the bright crescent along the top edge, fading round the sides;
   - a faint cool strip in front: a whisper along the bottom edge.
4. **Layers:**
   - the body: one render, since the knob is smooth and the lamps never move. The atlas's 16 frames are that render copied, so the format's 9° period stays and every app's code reads it unchanged;
   - the pointer alone (the page turns it);
   - the shadow alone, shot 76/62.5 wider than the body: every app draws that layer at 76 % of the knob's box against the body's 62.5 % (Flipcopy's `knob.css`), so drawn there it sits under the body at the body's own scale and fades out inside its frame.
5. **WebP:** the atlas is lossless (quality 100), because a lossy one blocks the dark satin's gradient. Its 16 identical frames still make it only 24 KB.

**UI:** unchanged. Every app's knob reads `hardware.json`'s `knob` entry as before: the shadow, the cap at the atlas frame, the pointer turned to the value, and the arc and ticks in SVG.

## 2. Motorized fader (it moves by itself with automation)

It's the same fader, but when automation is playing it glides to the host value *physically*:
- Target = `param.value` from the `ui_frame` poll.
- Approach it with a spring (`v += (target - x) * k; v *= damping; x += v`) instead of snapping. A 20–30 ms "motor" lag reads as a real motor.
- Add a faint servo whine through `ui_sfx` when it moves more than 5 % in one frame (optional, and off by default).
- **Touch-sense:** while the user holds the cap, the poll must not move it. `useParam` already ignores host frames during a drag.

## 2b. The horizontal slider: an app's level, its tail, its strength (owner, 2026-10-06)

Not the mixer's fader: the small sliders around an app — a preview's volume, a setting's level. `blender/fader.py --only slider` renders **the thumb alone** (`slider_thumb`): the fader cap's gray satin lacquer on a rounded pill with five grip grooves cut across it. `hardware.json` records the pill's own size inside the frame (`thumb.pill`).

**UI:** keep the native `<input type="range">` (its keys, its value, its label). Style `::-webkit-slider-thumb` as the pill itself and spill the render's frame past it (`background-size` = frame ÷ pill), so it travels to the groove's very ends. Draw the groove and the lit run on `::-webkit-slider-runnable-track`, the run meeting the thumb's centre: `thumb/2 + (100% − thumb) × share`. Give the thumb a box shadow down and right; a rendered shadow's frame would keep it short of the ends. ⚠ Chromium sizes the thumb part by `width` and `height` alone, not `inline-size`. ⚠ An image handed to a stylesheet through a custom property resolves against that stylesheet's address: give it a URL already resolved against the page (Flipcopy's `Range.tsx`, `slider.css`, `art()`).

## 3. Crossfader / morph slider with live blend

The A/B slot morph in Scorch 2 is a crossfader. **Visual:** two tinted halves of the track fill from each end toward the cap, with the glow shifting from A's colour to B's. **Code:** set a CSS variable, `el.style.setProperty('--mix', value)`, and let the CSS gradients use `calc(var(--mix) * 100%)`.

## 4. Glass tube "liquid" slider

The liquid tube in `15-Shader-Effects.md` works as a slider too: the liquid level *is* the value.

## Let Claude Code do it

```text
Read Freally\11-Faders-and-Sliders.md. Write art/blender/fader.py (conventions as Freally\blender\gear_knob.py)
to render a studio fader: panel+track, cap alone, cap shadow alone, top-down ortho at 2x, and
fader.json with the track's start/end pixels. Build src/fx/fader/Fader.tsx using fx/useParam and
fx/useFrameLoop: vertical drag, Shift = fine, double-click reset, spring-follow of host automation
(motorized feel), no React re-renders per frame. Screenshot 0, 0.5, 1.
```
