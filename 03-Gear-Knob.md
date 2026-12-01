# 03 — The machined gear knob

![gear knob](previews/gear_knob.png)

**What it is:** a big metal knob with a scalloped "gear" rim, a radially brushed aluminium cap with the classic spinning cone highlight, a glowing accent ring, a small pointer, a soft drop shadow, a value arc with DRY and WASH labels, and a big number readout.

**The secret that makes rendered knobs look real:** *the lighting never turns with the knob.* When you rotate a flat picture of a knob in CSS, its highlights rotate too, and that instantly looks fake. This build avoids it:

- The **cap and ring are round and radially brushed**, so they look identical at every angle. They never need to rotate.
- The **gear rim repeats** every 360° ÷ 24 scallops = **15°**. Rendering just **16 frames of one 15° period**, with the lights fixed, covers every angle the rim can ever show. The UI shows frame `(angle mod 15°) ÷ 0.9375°`.
- Only the **pointer** (emissive, so lighting doesn't matter) rotates in CSS.

Result: 16 frames instead of 128+, correct lighting at every angle, and about 16 MB instead of 180 MB.

Files: `blender/gear_knob.py`, `ui-kit/src/fx/knob/GearKnob.tsx`, renders in `renders/gear_knob/`.

---

## Part A: Build it in Blender by hand

1. **New scene**, delete the cube. Camera at (0, 0, 10), rotation (0, 0, 0), **Orthographic**, scale **2.55**, resolution **512 × 512**.
2. **Rim:** Shift+A → Mesh → **Cylinder** (Vertices 192, Radius 1, Depth 0.34). Move it up so its base sits on Z = 0.
3. **Scallops:** Shift+A → Cylinder (Vertices 48, Radius 0.12, Depth 1), placed at X = 1.03. Add Modifier → Generate → **Array**: Count 24, uncheck Relative Offset, check **Object Offset**. Use an Empty rotated 15° on Z at the centre as the offset object. Select the rim, add **Boolean** → Difference → Object = the scallop cylinder, and hide the scallops. (The script builds the same outline mathematically, with flat lands and round scoops.)
4. **Chamfer:** on the rim add **Bevel**: Amount 0.05, Segments 5, Limit Method Angle 28°, Shading → **Harden Normals**. That rounded edge is what catches the light.
5. **Cap:** a Cylinder with Radius 0.72 and Depth 0.08 on top, plus a Bevel of 0.03.
6. **Accent ring:** Shift+A → **Torus** (Major 0.765, Minor 0.021) between cap and rim. Material: Principled with **Emission Color = your accent** (Freally lime `#79d920`), Strength 1.3. Keep it low so it stays lime and doesn't clip to white.
7. **Pointer:** a small 4-sided cone (a diamond) at the cap's 12 o'clock, same emissive material. **Put it on its own** (it gets its own render).
8. **Materials:**
   - Rim: Principled, Metallic 1, Base `#3d3d44`, Roughness 0.26, **Anisotropic 0.55**. Add → Input → **Tangent**, set to **Radial** with Axis **Z**, and plug it into **Tangent**.
   - Cap: Metallic 1, Base `#cfd0d4`, Roughness 0.26, **Anisotropic 0.92**, same radial Tangent. Lathe grooves: Texture Coordinate (Object) → Separate XYZ → Combine (X, Y, 0) → Vector Math **Length** → Math × 260 → Math **Sine** → **Bump** (Strength 0.12) → Normal.
9. **Lights, the important part.** Metal shows *reflections*, not light:
   - World: nearly black.
   - **Key:** Area light, size 1.4, 1500 W, at (−3.6, 3.6, 3.0), aimed at the centre. This makes the cone highlight.
   - **Kicker:** Area, size 1.2, 420 W, cool tint, at (3.4, −3.4, 2.6).
   - **Top:** Area, size 6, 250 W, straight above, with **Ray Visibility → Glossy off**. It lights without showing up as a big white blob in the cap.
10. **Shadow catcher:** a big plane at Z = 0 with Object → Visibility → Mask → **Shadow Catcher** on. Render tab: Film → **Transparent**, View Transform **Standard**.
11. **Render the layers:**
    - `shadow.png`: hide the knob from the **camera** only (Object → Visibility → Ray Visibility → Camera off), so it still casts. Hide the pointer. F12.
    - `pointer.png`: only the pointer visible to camera. F12.
    - **16 body frames:** pointer hidden, shadow plane hidden. For k = 0…15, rotate the rim (the cap and ring are parented to it) to **−k × 0.9375°** on Z, render, and save `body_00.png` … `body_15.png`. (Negative Z means clockwise seen from above.)
12. **Pack** the 16 frames into a 4×4 atlas (the script does this for you) and export WebP.

## Part B: Or run the script (does all of Part A in about a minute)

```bat
blender -b --factory-startup --python "Freally\blender\gear_knob.py" -- ^
  --out "Freally\renders\my_knob" --size 512 --samples 64 --accent 79d920 --scallops 24 --frames 16 --gpu
```
Outputs: `body_atlas.webp`, `pointer.webp`, `shadow.webp`, `gear_knob.json` (plus PNG masters and the separate frames).

Change the look with flags: `--accent 22d3ee` (cyan ring), `--scallops 32` (finer gear: the period becomes 11.25°, and the JSON tells the UI). Edit the material values at the top of the script for gold, black anodised or copper.

## Part C: Use it in React

```tsx
import meta from '../public/ui/gear_knob/gear_knob.json';
import { GearKnob } from './fx/knob/GearKnob';

<GearKnob paramId="wash" meta={meta} assetsBase="./ui/gear_knob" size={260}
          label="WASH AMOUNT" leftLabel="DRY" rightLabel="WASH" />
```
It handles drag (Shift = fine), double-click reset, wheel, arrow keys, host automation (it follows the `ui_frame` poll) and smoothing. The frame pick, pointer angle, arc and number all update in one `requestAnimationFrame`, with no React re-renders.

## Part D: Let Claude Code do it

```text
Read "C:\Users\miken\Desktop\Havoc Software\Freally\03-Gear-Knob.md" and
Freally\blender\gear_knob.py. Using my newest blender.exe, render a gear knob for <product>:
--accent <hex> --scallops 24 --frames 16 --size 512 --samples 96 --gpu, into
art/renders/gear_knob, then copy the .webp files and gear_knob.json to public/ui/gear_knob/.
Add <GearKnob paramId="<id>" .../> to <component> (copy Freally\ui-kit\src\fx if missing).
Add the FloatParam `<id>` and wire it per Freally\16-Wiring-to-Rust.md. Screenshot it with
Playwright at 0, 0.5 and 1.0 on my panel colour and show me.
```

## Part E: Perfect it

- **Different knob, same trick:** any knob whose outline repeats (knurling, gear teeth, fluting) needs only one period of frames. A knob with a *non*-repeating feature (a painted line on the rim, a skirt number) needs a full 360° filmstrip, or better, keep that feature on its own rotating layer like the pointer.
- **Frames:** 16 per period looks continuous at normal drag speeds. Use 24 for slow, huge knobs.
- **Size:** render at 2× display. Don't ship masters bigger than you display; `include_dir!` puts every byte in the binary.
- **Shadow:** soft and offset away from the key light. The component masks the shadow's edges so it never shows a hard square.
- **Feel:** keep `approach(..., 20)`. Faster feels twitchy, slower feels laggy. Add detents for stepped params: snap the value, and play a tiny click through the plugin (see `09`).
- **Panel match:** this look is dark metal on a loud colour. On Freally's dark theme, try a lighter cap (Base `#e6e7ea`) and the lime ring.

**Troubleshooting:** the cap is blown out white → the top light is showing in the reflections (turn Glossy off on that light) or the world is too bright. The rim looks flat → the bevel is too small, or the key light is too high (lower it to about 30° elevation). The frames "pop" → your period or step doesn't match the JSON (rerun the script, don't edit by hand).
