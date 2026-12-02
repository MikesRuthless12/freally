# The Freally playbook, recovered (2026-11-29/30)

This folder is the **Freally playbook**: the Blender scripts, their renders and the shared sets that every Freally app copies in byte for byte. The apps find it as `../Freally` beside their own folder, or at `FREALLY_PLAYBOOK_DIR`. Their gates `art:fader`, `art:ui-sfx`, `art:meters`, `cargo xtask sync-hardware` and `sync-os` read it.

The original folder lived only on this PC. It was deleted on **2026-11-26, Thanksgiving night**, with the rest of `Havoc Software`. Two sources brought it back, and each piece below says which one, and how sure it is:

- **Windows' System Restore snapshot of 2026-11-26 20:32**, about an hour before the loss. The SSD had already blanked many of the deleted files' blocks, so a file read from it is trusted only when it passes the checks: no blanked block, valid text, and line endings that don't change mid-file.
- **Claude Code's own records of its sessions**: every whole-file backup, edit and read it made of a playbook file.

## What is here

| Path | Source | How sure |
|---|---|---|
| `renders/hardware/{dark,light}/` (`hardware.json`, `*.webp`, `*.png`, `frames/`) | the apps' sealed copies (Freally MIDI Master `public/ui/fader/`, Freally OS `assets/hardware/`) | ✅ byte for byte against each app's manifest |
| `renders/sfx/ui/`, `ui-kit/src/fx/motion.json` | the apps' copies (identical in every app that has them) | ✅ byte for byte |
| `renders/meters/` | Freally Wavelyne `public/ui/meters/` | ✅ byte for byte |
| `renders/os/` | Freally OS `assets/os/` | ✅ byte for byte |
| `blender/fader.py` | rebuilt from the records: the 2026-11-17 version that made the current renders | ✅ exact: the same size as the snapshot's record of the file, every recorded edit replayed |
| `blender/os_mark.py` | the records (written whole on 2026-11-19) | ✅ exact, as above |
| `blender/ui_sfx.py`, `blender/render_stills.py` | the snapshot | passes every check; nothing to compare it with |
| Chapters `01`, `11`, `12`, `13` | the snapshot (`11` also from the records) | passes every check |
| `rust/Cargo.toml`, `lib.rs`, `ui_bridge.rs`; `ui-kit/` (config, `src/fx/` bridge, homography, `GearKnob.tsx`, `HeatOrb.tsx`, `dotFont.ts`, `useFrameLoop.ts`, `main.tsx`, the assets' `.json`); the `renders/*/…json` and render logs | the snapshot | passes every check |
| `.claude/skills/` (`dark-luxury-design`, `frontend-design`) | the snapshot, holes filled from the same skills in Freally Handscore | passes every check |
| `blender/gear_knob.py`, `lamp.py`, `os_wallpaper_f.py` | the snapshot | ⚠ **partial:** each lost block is marked `⟦RECOVERY: N bytes … could not be recovered here⟧`. They don't run until finished |
| `blender/copier.py`, `copier_sfx.py` | Freally Flipcopy `art/blender/` | ⚠ Flipcopy's copy, with the additions its `PATCHES.md` lists |
| `recovery/*.history.json` | every read, edit and write the records hold for a playbook file | the raw material for finishing the job |

**On disk but never committed:** chapter `03`, chapter `17` and `ui-kit/src/fx/print/renderPrint.ts` came back from the snapshot as they were, but each names one of the scrubbed sample packs. They stay in the folder, and `.git/info/exclude` keeps them out of every commit. Reword them before they ever join the repo.

## Still missing

The SSD blanked these, and no other copy is on this PC:

- **Chapters:** `README.md`, `02`, `04` to `10`, `14`, `15`, `16`, `18`. They were written in Claude Desktop chats, which still hold them: perhaps *Style research documentation*.
- **Blender scripts:** `orb_passes.py`, `os.py`, `printer.py`, `vu_meter.py` (partial text in `recovery/`).
- **The rest of `ui-kit/`:** `App.tsx`, `copier/CopyMachine.tsx`, `printer/MidiPrinter.tsx`, `room/RoomPad.tsx`, `orb/orbShaders.ts`, `print/clip.ts`, `print/loaders.ts`, `print/renderScreen.ts`, `sfx.ts`, `useKnobDrag.ts`, `useParam.ts`, `package-lock.json` (a new one was made on 2026-12-02 from `package.json`, for Gemini's review S-6; the original's exact versions are lost), `tools/shoot.py`.
- **`ui-kit/public/assets/`:** most images and sounds (blanked or damaged). Damaged copies are kept on the owner's recovery drive, not here.
- **`rust/clip.rs`, `rust/sfx.rs`:** Flipcopy and Unloop hold adapted versions, not copies.
- **`images/`:** the logo sources.

## Never in this repository

- ⛔ `intro-samples/`: the raw samples and their paths. They live in `%LOCALAPPDATA%\freally\intro-samples\`, which was never lost. Only each app's mixed `intro.wav` is committed, in the app.
- ⛔ `signing/`: keys. (`freally-shell.pfx` is Freally File Manager's certificate, safe in `%LOCALAPPDATA%\Freally\signing\`.)

Both are in `.gitignore`.
