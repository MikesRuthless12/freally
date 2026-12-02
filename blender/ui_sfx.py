"""
Freally UI FX - the INTERFACE sounds, synthesised from scratch, for every Freally app
=====================================================================================

The family's one set of interface sounds (owner, 2026-09-30): a dialog or popover
opening and closing, a docked panel shown and hidden, a panel popping out and
popping back in, and a short tick for reduced motion. "Soft glassy" (owner,
2026-10-05): short airy swells with a soft glass ping - an opening rises, a
closing falls, a panel gets a filtered slide.

Nothing here is a Blender render: it is plain numpy (classic DSP - band-passed
noise, a state-variable filter, decaying partials), beside copier_sfx.py because
that is where the playbook keeps its sounds. No samples, nothing borrowed.

THE RULES
  * Each sound is EXACTLY as long as its move. The durations are read from one
    table, Freally/ui-kit/src/fx/motion.json, which every app copies byte for
    byte and whose animations read the same numbers. A WAV is round(ms * 48)
    frames at 48 kHz - never a sample more, never one fewer.
  * Each sound is seeded by its own id (CRC-32 of the move's name), so adding a
    row to the table never changes another row's WAV.
  * Every file starts and ends at silence (a 1 ms fade in, an 8 ms fade out to
    exactly zero), so a sound cut off by the next one cannot click.
  * The set's manifest.json lists every file's path, bytes and SHA-256, and the
    table's own; each app's gate checks its copy against it.

Output: 16-bit PCM mono, 48 kHz (what the apps' players decode), peak -6 dBFS.

Run:  python ui_sfx.py                       (writes Freally/renders/sfx/ui/)
      python ui_sfx.py --out <dir> --motion <motion.json>
      python ui_sfx.py --check               (re-render in memory; exit 1 if any
                                              byte differs from the manifest)
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYBOOK = os.path.dirname(HERE)
MOTION = os.path.join(PLAYBOOK, "ui-kit", "src", "fx", "motion.json")
OUT = os.path.join(PLAYBOOK, "renders", "sfx", "ui")
PEAK_DB = -6.0


# ------------------------------------------------------------------ building blocks
class Voice:
    """One sound being built: a fixed-length buffer and its own random stream."""

    def __init__(self, move_id, ms, sr):
        self.sr = sr
        self.n = int(round(ms * sr / 1000.0))
        self.rng = np.random.default_rng(zlib.crc32(move_id.encode("utf-8")))
        self.t = np.arange(self.n) / sr
        self.buf = np.zeros(self.n)

    def at(self, frac):
        """A sample index a fraction of the way through the move."""
        return int(round(frac * self.n))

    def add(self, sig, start=0, gain=1.0):
        """Mix `sig` in from `start`, cut at the move's end."""
        end = min(self.n, start + len(sig))
        if end > start:
            self.buf[start:end] += gain * sig[: end - start]


def svf_bandpass(x, cutoff, q, sr):
    """A TPT state-variable band-pass whose cutoff moves per sample."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    g = np.tan(np.pi * np.clip(cutoff, 20.0, sr * 0.45) / sr)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    ic1 = ic2 = 0.0
    y = np.empty_like(x)
    for i in range(len(x)):
        v3 = x[i] - ic2
        v1 = a1[i] * ic1 + a2[i] * v3
        v2 = ic2 + a2[i] * ic1 + a3[i] * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        y[i] = v1
    return y


def glide(f_from, f_to, n):
    """An exponential frequency glide over n samples."""
    return f_from * (f_to / f_from) ** np.linspace(0.0, 1.0, n)


def eased(n, rising=True):
    """The move's own feel as an amplitude curve: a quick swell that settles."""
    u = np.linspace(0.0, 1.0, n)
    shape = np.sin(np.pi * np.minimum(1.0, u * (1.6 if rising else 1.25)) / 2.0) ** 2
    return shape * (1.0 - u) ** (0.6 if rising else 0.9)


def air(v, f_from, f_to, q=2.2, level=1.0, rising=True):
    """Breath through a moving band-pass: the move's whoosh, as long as the move."""
    noise = v.rng.standard_normal(v.n)
    sweep = glide(f_from, f_to, v.n)
    out = svf_bandpass(noise, sweep, q, v.sr)
    out /= max(1e-9, np.max(np.abs(out)))
    v.add(out * eased(v.n, rising), 0, 0.55 * level)


def glass(v, f0, start_frac, decay, level=1.0):
    """A soft glass ping: inharmonic partials, each dying faster than the last."""
    start = v.at(start_frac)
    n = v.n - start
    if n <= 0:
        return
    t = np.arange(n) / v.sr
    ratios = (1.0, 2.32, 4.25, 6.63)
    amps = (1.0, 0.42, 0.18, 0.08)
    phase = v.rng.uniform(0, 2 * np.pi, len(ratios))
    sig = np.zeros(n)
    for r, a, p in zip(ratios, amps, phase):
        sig += a * np.sin(2 * np.pi * f0 * r * t + p) * np.exp(-t * r ** 0.6 / decay)
    attack = np.minimum(1.0, t / 0.002)
    v.add(sig * attack, start, 0.5 * level)


def bloop(v, f_from, f_to, length_frac, level=1.0):
    """A rounded sine whose pitch glides - the 'pop' of a panel popping."""
    n = min(v.n, v.at(length_frac))
    f = glide(f_from, f_to, n)
    phase = 2 * np.pi * np.cumsum(f) / v.sr
    env = np.sin(np.pi * np.linspace(0.0, 1.0, n)) ** 1.5
    v.add(np.sin(phase) * env, 0, 0.6 * level)


def finish(v):
    """DC out, a 1 ms fade in and an 8 ms fade out to exactly zero, peak -6 dBFS."""
    x = v.buf - np.mean(v.buf)
    fade_in = min(v.n, int(0.001 * v.sr))
    fade_out = min(v.n, int(0.008 * v.sr))
    x[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    x[v.n - fade_out:] *= np.cos(np.linspace(0.0, np.pi / 2, fade_out)) ** 2
    x[-1] = 0.0
    peak = np.max(np.abs(x))
    if peak > 0:
        x *= 10 ** (PEAK_DB / 20.0) / peak
    return x


# ------------------------------------------------------------------ the sounds
def modal_open(v):
    air(v, 700, 5200, level=1.0, rising=True)
    glass(v, 1760, 0.0, 0.050, level=0.9)
    glass(v, 2637, 0.38, 0.030, level=0.45)


def modal_close(v):
    air(v, 4600, 650, level=0.9, rising=False)
    glass(v, 1318.5, 0.0, 0.045, level=0.8)


def panel_show(v):
    air(v, 320, 3800, q=1.6, level=1.0, rising=True)
    bloop(v, 196, 294, 0.85, level=0.35)
    glass(v, 2093, 0.70, 0.022, level=0.55)


def panel_hide(v):
    air(v, 3600, 300, q=1.6, level=1.0, rising=False)
    bloop(v, 294, 175, 0.80, level=0.35)
    glass(v, 1568, 0.0, 0.035, level=0.5)


def panel_pop_out(v):
    bloop(v, 330, 1250, 0.45, level=1.0)
    air(v, 900, 6000, q=2.8, level=0.45, rising=True)
    glass(v, 2637, 0.36, 0.040, level=0.7)


def panel_pop_in(v):
    bloop(v, 1250, 330, 0.45, level=1.0)
    air(v, 5200, 800, q=2.8, level=0.4, rising=False)
    glass(v, 1175, 0.50, 0.035, level=0.6)


def tick(v):
    glass(v, 3136, 0.0, 0.007, level=1.0)


SOUNDS = {
    "modal.open": modal_open,
    "modal.close": modal_close,
    "panel.show": panel_show,
    "panel.hide": panel_hide,
    "panel.popOut": panel_pop_out,
    "panel.popIn": panel_pop_in,
    "still": tick,
}


# ------------------------------------------------------------------ files
def wav_bytes(x, sr):
    pcm = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2").tobytes()
    header = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16)
    return header + fmt + b"data" + struct.pack("<I", len(pcm)) + pcm


def render(motion_path):
    """Every sound the table names: {file name: (move id, ms, frames, bytes)}."""
    with open(motion_path, "rb") as f:
        table = json.loads(f.read().decode("utf-8"))
    sr = int(table["sampleRate"])
    rows = list(table["moves"].items()) + [("still", table["still"])]
    out = {}
    for move_id, row in rows:
        make = SOUNDS.get(move_id)
        if make is None:
            sys.exit(f"ui_sfx.py: no sound is written for the move '{move_id}' - add one to SOUNDS")
        name = row["sound"]
        if not plain_wav_name(name):
            sys.exit(
                f"ui_sfx.py: the move '{move_id}' names its sound {name!r} - "
                "it must be a plain .wav file name, written inside --out"
            )
        v = Voice(move_id, float(row["ms"]), sr)
        make(v)
        out[name] = (move_id, row["ms"], v.n, wav_bytes(finish(v), sr))
    return out


def plain_wav_name(name):
    """A plain file name ending in .wav: no folder of either kind, no drive,
    nothing that leads out of --out. The name came from the motion table as
    written, so a crafted table passed with --motion could overwrite any
    file the user could write (Gemini's review, S-2)."""
    return (
        isinstance(name, str)
        and len(name) > len(".wav")
        and name.endswith(".wav")
        and not any(c in name for c in "/\\:")
        and name not in (".", "..")
    )


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files, motion_path):
    with open(motion_path, "rb") as f:
        table = f.read()
    return {
        "set": "freally-ui-sfx",
        "about": "The Freally family's interface sounds, made by Freally/blender/ui_sfx.py from the timing table below. Apps copy these files and never re-make them; each app's gate holds its copy to this manifest byte for byte.",
        "by": "blender/ui_sfx.py",
        "motion": {"path": "ui-kit/src/fx/motion.json", "bytes": len(table), "sha256": sha256(table)},
        "files": [
            {
                "path": name,
                "move": move_id,
                "ms": ms,
                "frames": frames,
                "bytes": len(data),
                "sha256": sha256(data),
            }
            for name, (move_id, ms, frames, data) in sorted(files.items())
        ],
    }


def manifest_text(m):
    return json.dumps(m, indent=2, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--motion", default=MOTION)
    ap.add_argument("--check", action="store_true", help="re-render and compare with the manifest; write nothing")
    args = ap.parse_args()

    files = render(args.motion)
    m = manifest(files, args.motion)
    if args.check:
        path = os.path.join(args.out, "manifest.json")
        with open(path, "r", encoding="utf-8") as f:
            kept = f.read()
        if kept != manifest_text(m):
            sys.exit(f"ui_sfx.py --check: a re-render does not match {path}")
        print(f"ui_sfx.py --check: {len(files)} sounds reproduce the manifest")
        return
    os.makedirs(args.out, exist_ok=True)
    for name, (_, _, _, data) in files.items():
        with open(os.path.join(args.out, name), "wb") as f:
            f.write(data)
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(manifest_text(m))
    for row in m["files"]:
        print(f"{row['path']:24} {row['move']:13} {row['ms']:>4} ms  {row['frames']:>6} frames  {row['sha256'][:12]}")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
