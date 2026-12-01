# 17 — Copy-paste prompts for Claude Code

Run these from the product repo you want to change (MIDI Master, Unloop, Oscillate, or a new one). Each prompt tells Claude Code which guide to read first, so the full details come from this folder rather than from memory. Replace the `<…>` parts.

**Tip:** start each session with prompt 0, so Claude Code finds Blender once and remembers the path for the rest of the session.

---

## 0. Set up the pipeline in this repo

```text
Read "C:\Users\miken\Desktop\Havoc Software\Freally\README.md" and 01-Setup-Blender-and-Your-Pipeline.md.
1) Find my newest blender.exe under "C:\Program Files\Blender Foundation\" (or Steam) and tell me
   the version. Run it once with -b --factory-startup --python-expr "import bpy; print(bpy.app.version_string)".
2) Create art/blender/ and copy the scripts from Freally\blender\ into it. Create art/renders/
   (gitignored) and public/ui/.
3) Copy Freally\ui-kit\src\fx into src/fx. For any file that already exists, show me a diff first.
4) Add npm scripts: "art:knob", "art:orb", "art:printer", "art:copier", "art:sfx" that run the
   matching script with --gpu into art/renders/<name> and then copy WebP/JSON/WAV into public/ui/<name>.
   Add a small node script (sharp) for PNG->WebP (quality 92, keep alpha); keep data PNGs (orb_data,
   matte_*) as PNG.
5) Run npm run typecheck and tell me what you changed.
```

## 1. Heat orb (Scorch style)

```text
Read Freally\02-Heat-Orb-Scorch-Style.md and Freally\16-Wiring-to-Rust.md.
Render the orb passes (npm run art:orb, --size 1024 --samples 128 --seed <n>), mount
<HeatOrb paramId="chaos" mode="textured" assetsBase="./ui/orb" size={420} palette={<0 fire|1 plasma>}/>
as the centrepiece of <component>, add the `chaos` FloatParam + ui_bridge (Step 1-3 of 16) and
make it drive <which DSP>. Verify: typecheck, build, cargo check, Playwright screenshots at
0/0.25/0.5/0.75/1, and host automation moving the orb in the standalone.
```

## 2. Gear knob

```text
Read Freally\03-Gear-Knob.md. Render a gear knob (npm run art:knob with --accent <hex>
--scallops <n> --frames 16 --size 512 --samples 96), mount <GearKnob paramId="<id>" meta={...}
assetsBase="./ui/gear_knob" label="<LABEL>" leftLabel="<L>" rightLabel="<R>"/> in <component>,
add the FloatParam and wiring from 16. Screenshot 0/0.5/1 on our panel colour.
```

## 3. MIDI printer that prints the real clip

```text
Read Freally\04-MIDI-Printer.md, 06-Printing-Real-MIDI-and-Audio-onto-Paper.md,
09-Sound-Effects-for-Your-Machines.md and 16-Wiring-to-Rust.md.
1) npm run art:printer (--accent <hex> --glow <hex> --width 1600 --height 1200 --samples 128).
2) rpc `print_clip` returns the current pattern as a MidiClip (or the loaded audio as an AudioClip,
   using Freally\rust\clip.rs or our existing decoders).
3) Mount <MidiPrinter> with clip from print_clip, brand "<PRODUCT NAME>", sfx=playSfx,
   onDragOut -> our existing drag_start, PREV/NEXT stepping a print history, SAVE saving the clip.
4) UI sounds via Freally\rust\sfx.rs (ui_sfx), muted while the transport plays.
5) Verify with Playwright: a printed MIDI page and a printed audio page; cargo test.
```

## 4. Xerox copy machine (MIDI ↔ audio), in the plugin

```text
Read Freally\05-Copy-Machine-MIDI-to-Audio.md, 06, 09 and 16.
1) npm run art:copier (UI mode: --width 1600 --height 900 --samples 128 --lid-frames 10).
2) Accept a dropped .mid or audio file (reuse our drop path), publish it as `copier_source`.
3) `copier_convert` runs on a worker (mailbox like export.rs): MIDI->audio through our synth,
   audio->MIDI through extract::split. Publish `copier_result` (Clip JSON) and write the temp
   .wav/.mid for drag_start.
4) Mount <CopyMachine source result onStart onDragOut sfx>. START must work only when a
   source is on the glass; the scan keeps sweeping until the result exists.
5) Verify every phase with Playwright (data-phase attribute) for both directions.
```

## 5. Xerox copy machine: the promo video with my clip

```text
Read Freally\05-Copy-Machine-MIDI-to-Audio.md (Part D). Using my blender.exe, run
Freally\blender\copier.py --animate --source "<my .mid or audio>" [--result "<our real bounce or extracted .mid>"]
[--bpm <n>] --width 1920 --height 1080 --samples 64 --gpu --out "<folder>".
Make sure copier_sfx.py is next to copier.py so the MP4 has sound. When it finishes, give me the
MP4 path, and show me prints/original.png and prints/copy.png. If I ask for changes to timing,
edit the keyframe times in animate() (and pass the same times to copier_sfx.story()).
```

## 6. Room pad (Roam style)

```text
Read Freally\07-Room-Pad-Roam-Style.md. Add pos_x/pos_z params, mount <RoomPad>, then build and
render the Blender room from Part B (write the bpy script; export room.json floor corners via
world_to_camera_view) and pass background + floor. Implement the DSP mapping from Part C with
smoothing. Screenshot three positions and confirm automation moves the dot.
```

## 7. Generate animations (Unison style)

```text
Read Freally\08-Generate-Animations-Unison-Style.md and do its "Let Claude Code do it" section in <repo>.
```

## 8. Any other control from the cookbook

```text
Read Freally\<10|11|12|13|14|15>-<name>.md, recipe <n>, plus Freally\01 and Freally\16. Build it
end to end in <repo>: bpy script in art/blender (same conventions as Freally\blender\printer.py:
new scene, no bpy.ops for geometry, --out/--gpu flags, anchors JSON), renders in public/ui/<name>,
a React component in src/fx/<name> using fx/useParam + fx/useFrameLoop (no React re-render per
frame), Rust params/meters as in 16, and Playwright screenshots of its key states.
```

## 9. Brand pass across a product

```text
Read Freally\18-Polish-Performance-Troubleshooting.md ("Make it look like one product").
Re-render every Freally effect in <repo> with our palette: accent <hex>, signal <hex>, panel <hex>;
same key light direction (top-left) on every control; same camera style per device; update
palettes in orbShaders.ts/renderScreen.ts/renderPrint.ts. Then a full Playwright gallery screenshot.
```

## 10. Performance and QA pass

```text
Read Freally\18-Polish-Performance-Troubleshooting.md. In <repo>: measure asset bytes compiled into
the plugin (include_dir!), convert anything oversized, confirm one WebGL context per editor,
check the rAF loops idle when nothing moves, test 8 plugin instances open at once in the
standalone/host, verify reduced-motion paths, and report a table of before/after numbers.
```
