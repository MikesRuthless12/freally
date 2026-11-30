# 12 — Meters and screens: VU needles, LED ladders, spectrum, and CRT/LCD/nixie looks

All meters read the same way: the audio thread writes an atomic, the page polls `ui_frame` at about 30 Hz, and the page **animates between polls** at display rate. Never push audio to the page. (`rust/ui_bridge.rs` → `Meters::publish` has the real-time-safe version.)

---

## 1. Analog VU needle

**Blender:**
1. **Meter face:** a plane with an off-white, slightly yellow paper material and a subtle noise bump. The scale arcs and numbers are best as **HTML/SVG overlaid** (crisp and editable). If you want them in the render, use Text objects with an emission material.
2. **Needle:** a thin black box with a red tip. Put its **origin at the pivot** (3D cursor to the pivot point, then Object → Set Origin → Origin to 3D Cursor).
3. **Glass:** a slightly curved plane in front, with Transmission 1 and Roughness 0.05. It gives the reflection streak that sells it.
4. Render **face + glass without needle**, then **needle alone** (other objects hidden from camera), and export the pivot position in pixels as an anchor.

**UI (ballistics are everything):**
```ts
// Real VU: ~300 ms to 99 % - a critically damped spring on the needle angle
let pos = 0, vel = 0;
function stepNeedle(target: number, dt: number) {          // target = meter level 0..1
  const k = 90, c = 2 * Math.sqrt(k);                       // critically damped
  vel += (k * (target - pos) - c * vel) * dt;
  pos += vel * dt;
  needle.style.transform = `rotate(${-48 + pos * 96}deg)`;  // -48° .. +48°
}
```
Set `transform-origin` to the pivot. Add a little overshoot (`c = 1.4 * Math.sqrt(k)`) for a cheaper, bouncier meter.

## 2. LED ladder / ring (peak meter, knob ring)

No Blender needed: SVG `<rect>`s or arc segments with a filter glow. The ladder segments light from green to amber to red, peak-hold for 1 s, then fall back at 12 dB/s. If you want real LED domes, render **one** LED "on" and "off" in Blender and stamp it N times.

## 3. Realistic spectrum analyser

- **Rust:** an FFT on a copy of the output. Do it on a worker, never the audio thread: the audio thread pushes samples into a lock-free ring buffer, and the worker computes a 2048-point FFT at 30 Hz, maps it to **1/6-octave bands**, and applies **−4.5 dB/octave tilt compensation** (so pink noise looks flat, like pro analysers). Publish the bands as an array in `ui_frame`.
- **UI:** draw on a canvas. A filled gradient under a smooth curve (Catmull-Rom through the band points), a thinner peak-hold line, and a slow-decaying "ghost". **Rise fast, fall slow** (attack about 10 ms, release about 300 ms), done in the UI loop between polls.
- **Make it look expensive:** a 1 px lighter top line, a vertical gradient fill that fades to transparent, and a faint grid at octave lines.

## 4. Screen looks (for any device's display)

These are all overlays on a `<canvas>` warped onto a render's screen quad with `quadTransform` (see `04`):

| Look | Recipe |
|---|---|
| **LCD** (the printer) | dark navy background, lime content, glow via `shadowBlur`, **scanlines** (1 px dark line every 3 px), a slight vignette |
| **CRT / oscilloscope** | draw the trace additively (`globalCompositeOperation='lighter'`); keep the last frame at 85 % opacity for **phosphor persistence**; add a barrel-warp shader or just a radial vignette and RGB-offset glow |
| **Nixie tubes** | render one tube glass + mesh grid in Blender (Transmission glass, dark mesh); draw the digits as orange glowing HTML text with `text-shadow: 0 0 6px #ff7a18, 0 0 18px #ff4d00` behind the grid layer |
| **VFD (vacuum fluorescent)** | cyan-teal segments `#51f5d6`, a faint "off segment" ghost at 8 % opacity, horizontal grid lines |
| **E-ink** | no glow, a paper-grey background, and a brief invert flash on redraw |

**Glass on top:** render the screen glass alone (black + reflections), as `printer.py` does with `screen_glass.png`, and lay it over the canvas with `mix-blend-mode: screen` at 30–60 %.

## Let Claude Code do it

```text
Read Freally\12-Meters-and-Screens.md recipe <n>. Implement it in <repo>: the Rust side (atomics
or a worker FFT with a lock-free ring buffer; never allocate or lock on the audio thread),
the ui_frame fields, and a React component in src/fx/meters/ that animates between polls with
the ballistics described. If a Blender render is involved, write the bpy script following
Freally\blender\printer.py conventions and export the anchors. Screenshot silence, -18 dBFS
pink noise, and a 0 dBFS sine.
```
