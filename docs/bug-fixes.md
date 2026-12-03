# Bug fixes: Freally

Every bug fixed in Freally, newest first: what broke, why, and how it was fixed, in the
words of the commit that fixed it, with its hash and date. Part of the changelog.

Gathered from the history by Freally Bugs' `fixes/harvest.py` (the owner, 2026-12-03:
*"i need all my repos/apps bug fixes to be somewhere and how i fixed them, like the
cause and everything as a part of my changelogs"*). It is run again after each fix;
a fix's commit says what broke, why, and how it was fixed.

8 fixes, the newest on 2026-12-02.

## 2026-12

### ui-kit: a lockfile, so an install takes the same versions every time (Gemini's review, S-6)

`e4e05cd`, 2026-12-02

ui-kit/package.json names its dependencies with caret ranges, and its
package-lock.json was lost with the SSD (RECOVERY.md), so each install
took whatever the registry had that day. A new lockfile, made with
`npm install --package-lock-only --ignore-scripts` (nothing installed,
no install script run), pins every package: react and react-dom
19.3.1, vite 7.3.8, typescript 5.8.3, @vitejs/plugin-react 4.7.0.
Install with `npm ci`. npm audit on it: 0 vulnerabilities. RECOVERY.md
says it is new, not the lost original.

Test (ui-kit/test/lockfile.test.mjs, watched failing first: there was
no lockfile): the lockfile pins every dependency package.json names.
The ui-kit's tests pass (5).

### GearKnob: its atlas url() is quoted and escaped, and its accent must be a hex colour (Gemini's review, S-5)

`5b1c133`, 2026-12-02

GearKnob put `${assetsBase}/${meta.files.atlas}` into an unquoted CSS
url(), and meta.accent straight into drop-shadow(). A path with a space
or a bracket broke the atlas image. A crafted path, or an accent like
"red) url(https://elsewhere/x)", could close the function and load
something else. The metadata is the project's own render output (the
real accent is #79d920), but the component takes any.

knobStyle.ts:
- cssUrl() quotes the path and escapes \, " and line breaks, so it can
  neither break the value nor end it early.
- accentColor() passes a #hex colour (3, 4, 6 or 8 digits) and turns
  anything else into `transparent`, so the glow is simply absent.
GearKnob uses both. The img src attributes were already safe: React
escapes attributes.

(the rest: `git show 5b1c133`)

### ui_bridge.rs: a param_set without a number is refused, and ui_frame reads a bounded number of ids (Gemini's review, S-4)

`ade38a9`, 2026-12-02

- param_set read `value` with unwrap_or(0.0). A missing, null or
  non-numeric value (JSON turns a page's NaN into null) set the
  parameter to its minimum and reported success. It is now refused with
  an error, which the page's bridge already catches. param_value()
  holds a good value to 0..1, as before.
- ui_frame collected every id the page sent into a new Vec, however many,
  on the host's GUI thread. frame_ids() reads them in place, at most
  MAX_FRAME_IDS (64; the template draws four).

Tests (both watched failing first, against stubs with the old
behaviour): a value missing, null or a string is refused, 0.25 passes,
7 is held to 1; 10,000 ids read as 64, two read as two, none as none.

(the rest: `git show ade38a9`)

### copier.py: a damaged or crafted MIDI or WAV file ends in a ValueError, never a crash or a runaway allocation (Gemini's review, S-3)

`fe6d799`, 2026-12-02

The copier's readers parse the user's --source, --result and --copies
files with no bounds checks. Each of these was watched failing first:
- a file cut short, or a track longer than the file: IndexError;
- a time division of 0: ZeroDivisionError; an SMPTE division (top bit
  set) was read as ticks per beat;
- a variable-length number with no end: read off the end of the file;
- a tempo of 0: ZeroDivisionError;
- a time signature of 4/2^255 (a single byte): a 77-digit denominator;
  a numerator of 0: a later division by it;
- synth_midi sized its buffer from the last note, so one note a billion
  beats in asked numpy for 40 TiB;
- a WAV naming no channels or no rate: ZeroDivisionError; a cut format
  chunk: struct.error.

Now the MIDI parse runs inside read_midi's guard: a cut-short file is a
ValueError, and so are a zero or SMPTE division, a number past four
bytes, and a track running past the end of the file. A zero tempo and an
impossible time signature are ignored (the defaults stand). synth_midi
refuses a clip over MAX_SYNTH_SEC (30 minutes). The WAV reader refuses
no channels, no rate, or a cut format chunk.

(the rest: `git show fe6d799`)

### ui_sfx.py: a sound's file name must stay inside --out (Gemini's review, S-2)

`2985b28`, 2026-12-02

render() took each sound's output name from the motion table as written,
and main() wrote it with os.path.join(--out, name). A crafted table
passed with --motion could name "../../x.wav" or an absolute path and
overwrite any file the user could write. The table is the project's own
ui-kit/src/fx/motion.json, but the script takes any path.

A sound name must now be a plain .wav file name: no / or \, no drive
colon, not "." or "..". Anything else stops the run, naming the move.
The real table is unaffected: `ui_sfx.py --check` still reproduces the
shipped manifest, all 7 sounds, byte for byte.

Tests: blender/tests/test_ui_sfx.py, the playbook's first tests (plain
unittest; needs numpy, so run it with Blender's Python:
"<Blender>/4.5/python/bin/python.exe" -m unittest discover -s
blender/tests). The ten bad names (../, ../../, absolute, sub/, sub\,
C:\, C:x, "..", empty, .txt) were each watched rendering before the fix
and are refused after it. The real table still renders.

### Hardware set: a meter cell's recorded pixels are the upright tile's (Gemini's review, B-4)

`168b1f2`, 2026-12-02

render_meter renders the ladder's upright cell tiles at METER_TILE_W x
METER_PITCH, then turns the frame for the across (left-to-right) tiles, and only
after that wrote cell.px from the render settings. hardware.json therefore gave
the upright tiles the sideways tiles' size (24 x 48 for 48 x 24). The upright
size is now read before the frame turns, and the across tiles' size is recorded
beside it as cell.across_px.

Not re-rendered here: rendering rewrites the art in renders/hardware/, which is
left for a render run. The committed hardware.json keeps the old px until then;
nothing in this repository reads cell.px. The script compiles (py_compile).
Reviewed by Claude (simplify, code review, security review) before this push.

Not changed, and noted: Gemini's B-1, B-2 and B-5 here are files lost in the
November deletion and listed in RECOVERY.md (rust/sfx.rs and clip.rs, the ui-kit's
App, useParam, useKnobDrag and orbShaders, three Blender scripts with unrecovered
blocks). They need recovering, not coding.

### render_stills.py opens a .blend without running its embedded Python (Gemini's review, S-1)

`8182825`, 2026-12-02

bpy.ops.wm.open_mainfile(filepath=blend) honoured the user's auto-run preference, so a
.blend passed on the command line could run its own Python drivers or registered text
blocks. It now opens with use_scripts=False and load_ui=False. The copy-machine scene
has no drivers (no Blender script here adds one), so the stills render the same.

Checked: Blender 4.5.10 opens a file with these arguments ({'FINISHED'}); the script
parses. Reviewed by Claude (simplify, code review, security review) before this push.

### Oscillate is now Freally Wavelyne: every mention renamed, the shared kits re-synced from Freally Bugs, the docs rebuilt with their translations re-keyed (owner, 2026-12-01)

`19f16bc`, 2026-12-01
