# 13 — Spinning machines: tape reels, vinyl and tonearm, synced to the host

The one rule: **spin from the host transport, not a timer.** Read `ProcessContext::transport()` in Rust (`playing`, `pos_beats()`, `tempo`), publish it in `ui_frame`, and compute the angle from the song position. Then the reels stop when the DAW stops, scrub when it scrubs, and stay locked when it loops.

```rust
// audio thread, once per block (atomics only)
let t = context.transport();
shared.playing.store(t.playing, Ordering::Relaxed);
if let Some(beats) = t.pos_beats() { shared.pos_beats.store(beats as f32, Ordering::Relaxed); }
shared.tempo.store(t.tempo.unwrap_or(120.0) as f32, Ordering::Relaxed);
```
```ts
// UI: angle from position, smoothed between 30 Hz polls with the known tempo
const beatsNow = lastPolledBeats + (playing ? (performance.now() - polledAt) / 1000 * tempo / 60 : 0);
reel.style.transform = `rotate(${(beatsNow * 90) % 360}deg)`;   // 1/4 turn per beat
```

---

## 1. Tape reels (cassette or reel-to-reel)

**Blender:**
1. **Reel:** a cylinder with spoke holes (Boolean → Difference with an Array of 3 cutters around the centre, Count 3, 120°) in clear-smoke plastic (Transmission 0.8, Roughness 0.2).
2. **Tape pack:** a dark brown cylinder (Roughness 0.35, slight anisotropy) under the reel. Its **radius changes** as tape moves between reels.
3. **The trick again:** a spoked reel repeats every 120°, so render **frames covering one 120° period** (e.g. 24 frames = 5° steps) under fixed lights. Render the tape pack **separately at several radii** (e.g. 8 sizes).
4. Also render the body / window, and a **glass reflection** layer (screen blend).

**UI:** reel frame = `(angle mod 120°) / 5°`. Tape pack = the size nearest to `progress` (left pack shrinks, right grows), crossfading between neighbours. Real tape: angular speed ∝ 1 / pack radius. The small reel spins faster, which is the detail people notice.

## 2. Vinyl + tonearm

**Blender:**
1. **Platter:** a cylinder; **record:** a black cylinder with grooves via a sin(radius × 900) → Bump, radially anisotropic (the Tangent node's Radial mode, as on the gear knob cap), and a **label** as a separate textured disc.
2. The record is rotationally symmetric (grooves, sheen) **except the label**. So render the record **once** (static; its light never moves), and **rotate only the label** in CSS. The shimmering groove highlight stays put, like a real turntable under a lamp.
3. **Tonearm:** a separate layer with its pivot exported as an anchor. Render it at, say, 12 angles from rest to end-of-side (the arm catches light differently as it swings), or rotate one render in CSS for small angles (under 25°).

**UI:** label rotation from host beats: 33⅓ rpm = 200° per second at the song tempo you choose, or lock it to bars (one turn per bar reads great in a DAW). Tonearm angle = song progress through the loop or clip. Scratch: drag the label to scrub a preview through your plugin's preview voice.

## 3. Cogs and gears that turn with the audio

Meshing gears repeat per tooth. Render one tooth period per gear. Gear B turns at `-(teethA / teethB)` times gear A. Drive gear A from the `out` meter (turning faster when louder) with inertia, for "the machine is working".

## Let Claude Code do it

```text
Read Freally\13-Spinning-Machines.md recipe <n>. Publish transport (playing, pos_beats, tempo) from
process() via atomics and add it to ui_frame. Write art/blender/<name>.py (conventions as
Freally\blender\gear_knob.py: one rotational period of frames, fixed lights, separate
non-rotating layers) and a React component that derives angle from host beats, interpolating
between polls. It must stop when the transport stops and follow loops. Screenshot playing and stopped.
```
