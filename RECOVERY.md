# The Freally playbook, rebuilt (2026-11-29)

This folder is the **Freally playbook**: the Blender scripts, their renders and the shared sets that every Freally app copies in byte for byte. The apps find it as `../Freally` beside their own folder, or at `FREALLY_PLAYBOOK_DIR`. Their gates `art:fader`, `art:ui-sfx`, `art:meters`, `cargo xtask sync-hardware` and `sync-os` read it.

The original folder lived only on this PC and was lost on 2026-11-29, before it had ever been pushed. This repository is what could be put back. Each piece below says where it came from and whether it is exact.

## What is here

| Path | Came from | Exact? |
|---|---|---|
| `renders/hardware/{dark,light}/hardware.json`, `*.webp` | Freally MIDI Master `public/ui/fader/` (the 2026-11-17 set; Oscillate and File Manager hold the same bytes) | ✅ byte for byte |
| `renders/hardware/{dark,light}/*.png`, `frames/*.png` | Freally OS `assets/hardware/` (same `hardware.json` as above, so the same render) | ✅ byte for byte |
| `renders/sfx/ui/*.wav`, `manifest.json` | Freally MIDI Master `public/ui/sfx/ui/` (identical in all seven apps) | ✅ byte for byte |
| `ui-kit/src/fx/motion.json` | the apps' `src/fx/motion.json` (identical in six apps, and its SHA-256 is the one `renders/sfx/ui/manifest.json` names) | ✅ byte for byte |
| `renders/meters/meters.json`, `*.webp` | Freally Oscillate `public/ui/meters/` (2026-11-15) | ✅ byte for byte |
| `renders/os/os.json`, `{dark,light}/*.png` | Freally OS `assets/os/` | ✅ byte for byte |
| `blender/os_mark.py` | written whole by a session on 2026-11-19 | ✅ as written then |
| `11-Faders-and-Sliders.md` | a session's edit on 2026-10-31 (the whole text) | ✅ as of 2026-10-31 |
| `blender/fader.py` | a session's whole-file read, 2026-10-31 15:37 | ⚠ **older than the renders**: see below |
| `blender/copier.py`, `copier_sfx.py` | Freally Flipcopy `art/blender/` | ⚠ Flipcopy's copy, with the additions its `PATCHES.md` lists |
| `recovery/*.history.json` | every read, edit and write the session records hold for a playbook file | the raw material for finishing the job |

### `blender/fader.py` is not the version that made the current renders

This copy (982 lines) is from before the 2026-10-31 knob redesign. It makes 13 of the set's 31 pieces: no lamps, and no LED meter ladder. On 2026-11-17 the file had 1,379 lines. A session read 590 of them that day, and those reads are in `recovery/blender__fader.py.history.json` with their line ranges, together with the edits from both days. The renders it made are all here, byte for byte, so the apps lose nothing. Only re-rendering is affected until the script is finished. To finish it, rebuild the 1,109-line version of 2026-11-17 03:53 from the 2026-10-31 read and edits (the 03:53 reads check 680 of its lines), then the 1,379-line one from the 08:34 reads and the 270 lines added in between.

## What is still missing

- **The guide's other chapters:** `README.md` (partial text in `recovery/README.md.history.json`), `01-Setup-Blender-and-Your-Pipeline.md`, and the chapters between `01` and `11` (`06` covers prints and `09` the sound player, as the apps cite them).
- **Blender scripts:** `ui_sfx.py`, `os.py`, `os_wallpaper_f.py`, `lamp.py`, `vu_meter.py` (partial text in `recovery/`), `gear_knob.py`, `printer.py`.
- **Renders no app copies:** `renders/lamp/`, `renders/meters/preview/`, `renders/os/wallpaper-f/`, `renders/video_audio/`, `renders/video_midi/` (the copier story `.blend` files and videos), and the PNGs behind the meters and the sounds.
- **`ui-kit/`** apart from `motion.json`: `src/fx/print/clip.ts`, `src/fx/copier/CopyMachine.tsx`, `src/fx/` palette, `public/assets/media/test_clip.mid`. Flipcopy holds adapted versions, not copies.
- **`rust/clip.rs`, `rust/sfx.rs`:** Flipcopy and Unloop hold adapted versions, not copies.
- **`images/`:** the Freally logo sources (`Freally Bugs/icons/make_icons.py` reads them).

## Never in this repository

- ⛔ `intro-samples/`: the raw samples and their local paths (`samples.json`). Only each app's mixed `intro.wav` is committed, in the app.
- ⛔ `signing/`: the code-signing certificate (`freally-shell.pfx`) is a private key. It was lost with the folder; a new one has to be issued.

Both are in `.gitignore`.
