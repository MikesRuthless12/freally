"""
Freally UI FX - copier / printer SOUND DESIGN, synthesised from scratch
=======================================================================

Every sound here is generated with numpy (which ships inside Blender) - no
samples, no recordings, nothing borrowed. Two kinds of output:

  1) copier_story.wav   one track that matches copier.py's animation frame for
                        frame (paper lands, lid thud, beep, lamp, 6 fast scan
                        passes, rollers, the copy sliding out, fan winding down).
                        copier.py --animate muxes it into copier_story.mp4.
  2) one-shots for the plugin UI (the UI triggers them at each phase, so they
     are always in sync whatever the host's timing):
        sfx_place.wav  sfx_lid_close.wav  sfx_beep.wav  sfx_scan_start.wav
        sfx_scan_pass.wav (one lamp sweep - play on every reversal)
        sfx_eject.wav  sfx_dotmatrix_print.wav (the desktop printer, 2.6 s)

Run standalone:  python copier_sfx.py --out "C:/Users/you/Desktop/renders/sfx"
(or inside Blender: blender -b --python copier_sfx.py -- --out ...)
"""
import math, os, struct, sys
import numpy as np

SR = 48000
RNG = np.random.default_rng(20260924)

# ------------------------------------------------------------------ building blocks
def t_axis(sec):
    return np.arange(int(sec * SR)) / SR

def noise(sec):
    return RNG.standard_normal(int(sec * SR)).astype(np.float64)

def fft_filter(x, kernel):
    n = len(x) + len(kernel) - 1
    N = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(kernel, N), N)[:n]
    return y[len(kernel) // 2: len(kernel) // 2 + len(x)]

def bandpass(x, lo, hi, taps=1023):
    """Windowed-sinc band-pass (lo=0 -> low-pass, hi=None -> high-pass)."""
    m = np.arange(taps) - (taps - 1) / 2
    def lp(fc):
        return 2 * fc / SR * np.sinc(2 * fc / SR * m)
    h = (lp(hi) if hi else np.where(m == 0, 1.0, 0.0)) - (lp(lo) if lo else 0.0)
    return fft_filter(x, h * np.blackman(taps))

def resonator(freq, decay, sec=None):
    """Impulse response of a ringing body (a tap on plastic, a metal rail...)."""
    t = t_axis(sec or decay * 6)
    return np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)

def env_adsr(n, a, d, s, r, sustain_len):
    """Attack/decay/sustain/release envelope, times in seconds."""
    A, D, S, R = int(a * SR), int(d * SR), int(sustain_len * SR), int(r * SR)
    e = np.concatenate([np.linspace(0, 1, max(1, A)), np.linspace(1, s, max(1, D)), np.full(max(0, S), s), np.linspace(s, 0, max(1, R))])
    return np.pad(e, (0, max(0, n - len(e))))[:n]

def mix(*sigs):
    """Sum signals of different lengths (shorter ones are zero-padded)."""
    n = max(len(x) for x in sigs)
    return sum(np.pad(x, (0, n - len(x))) for x in sigs)

def place(track, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(track):
        return
    j = min(len(track), i + len(sig))
    track[i:j] += sig[: j - i] * gain

def click(bright=3000, decay=0.004, body=None):
    """A mechanical click: a noise tick through a bright band + an optional body resonance."""
    n = noise(0.03) * np.exp(-t_axis(0.03) / decay)
    c = bandpass(n, bright * 0.5, min(bright * 2.5, SR / 2 - 100), 255)
    if body:
        c = mix(c, 0.5 * fft_filter(n * 0.2, resonator(body, 0.02)))
    return c

def thud(f0=78, f1=46, sec=0.22):
    t = t_axis(sec)
    f = f1 + (f0 - f1) * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.06)

# ------------------------------------------------------------------ machine voices
def fan(sec, level=1.0):
    """Cooling fan: low rumble + gentle blade tone."""
    x = bandpass(noise(sec), 60, 700) * 0.6
    t = t_axis(sec)
    x += 0.08 * np.sin(2 * np.pi * 118 * t) + 0.04 * np.sin(2 * np.pi * 236 * t)
    return x * level

def stepper(speed_curve, base=520.0):
    """Stepper motor: a pulse train at the step rate, rung through the chassis.
    speed_curve: 0..1 per sample (carriage speed) - pitch rides it."""
    rate = base * (0.25 + 0.75 * speed_curve)
    ph = np.cumsum(rate / SR)
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(np.float64)
    body = mix(resonator(1850, 0.0025, 0.02), 0.6 * resonator(3900, 0.0012, 0.01), 0.8 * resonator(760, 0.004, 0.03))
    whine = fft_filter(pulses, body)
    t = np.arange(len(speed_curve)) / SR
    hum = 0.5 * np.sin(2 * np.pi * np.cumsum(rate * 0.25) / SR) + 0.25 * np.sin(2 * np.pi * np.cumsum(rate * 0.5) / SR)
    rumble = bandpass(noise(len(speed_curve) / SR), 150, 1800, 511) * 0.15
    return (whine[: len(t)] * 0.6 + hum * 0.12 + rumble[: len(t)]) * np.clip(speed_curve * 1.4, 0, 1)

def scan_pass(sec=0.42):
    """One lamp sweep: accelerate, glide, brake - then the reversal click."""
    n = int(sec * SR)
    x = np.linspace(0, 1, n)
    speed = np.clip(np.minimum(x / 0.18, (1 - x) / 0.14), 0, 1) ** 0.7
    s = stepper(speed, 640)
    rail = bandpass(noise(sec), 2500, 9000, 511) * 0.06 * speed      # rail/belt hiss
    out = mix(s, rail)
    place(out, click(3200, 0.003, body=900), sec - 0.02, 0.5)
    return out

def rollers(sec, wobble=31.0):
    """Paper transport: roller motor + paper friction fluttering at the roller rate."""
    n = int(sec * SR)
    x = np.linspace(0, 1, n)
    speed = np.clip(np.minimum(x / 0.1, (1 - x) / 0.08), 0, 1)
    m = stepper(speed, 380) * 0.8
    t = t_axis(sec)
    fr = bandpass(noise(sec), 900, 6000, 511) * (0.55 + 0.45 * np.sin(2 * np.pi * wobble * t)) * 0.22 * speed
    return mix(m, fr)

def paper_swoosh(sec=0.35, lo=1500, hi=9000):
    t = t_axis(sec)
    e = np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 2
    return bandpass(noise(sec), lo, hi, 511) * e * 0.5

def beep(freqs=(1320, 1760), each=0.07, gap=0.03):
    out = np.zeros(int((each + gap) * len(freqs) * SR))
    for i, f in enumerate(freqs):
        t = t_axis(each)
        tone = np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t) * 0.5
        place(out, bandpass(tone, 300, 5000, 255) * env_adsr(len(t), 0.003, 0.01, 0.8, 0.015, each - 0.03), i * (each + gap))
    return out

def lamp_on(sec=0.25):
    t = t_axis(sec)
    hum = (0.25 * np.sin(2 * np.pi * 120 * t) + 0.12 * np.sin(2 * np.pi * 240 * t)) * np.exp(-t / 0.09)
    return mix(hum, click(5000, 0.002) * 0.4)

def dotmatrix(sec=2.6, lines=46, head_hz=1250.0):
    """Impact printer: needle bursts across each line, ratchet line-feeds between."""
    out = np.zeros(int(sec * SR))
    per = sec / lines
    rng = np.random.default_rng(7)
    needle = mix(resonator(2600, 0.0009, 0.006), 0.7 * resonator(5200, 0.0006, 0.004))
    for i in range(lines):
        t0 = i * per
        burst = int(per * 0.72 * SR)
        pulses = np.zeros(burst)
        step = SR / head_hz
        k = 0.0
        while k < burst:
            if rng.random() < 0.62:                  # dots on this column
                pulses[int(k)] = 0.6 + 0.4 * rng.random()
            k += step
        head = fft_filter(pulses, needle)
        carriage = stepper(np.clip(np.minimum(np.linspace(0, 1, burst) / 0.1, (1 - np.linspace(0, 1, burst)) / 0.1), 0, 1), 900) * 0.25
        place(out, mix(head * 0.55, carriage), t0)
        place(out, click(2200, 0.005, body=320) * 0.8, t0 + per * 0.8)     # line feed ratchet
    place(out, thud(90, 60, 0.12) * 0.3, 0.0)
    return out

# ------------------------------------------------------------------ mastering + WAV
def master(x, peak_db=-1.0):
    x = x - np.mean(x)
    x = np.tanh(x * 1.2) / np.tanh(1.2)                   # gentle soft clip
    p = np.max(np.abs(x)) or 1.0
    return x / p * 10 ** (peak_db / 20)

def write_wav(path, x):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
                struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16) + b"data" + struct.pack("<I", len(data)) + data)
    return path

# ------------------------------------------------------------------ the story track (matches copier.py)
def story(seconds=11.0, land=3.1, lid_start=3.3, lid_hit=3.95, lid_bounce=4.1, lid_settle=4.3,
          t0=4.7, passes=6, per=0.40, eject_start=5.6, eject_end=8.5, ejects=None, beep_at=None):
    """The story's sound track. `ejects` is one (start, end) per copy page when
    several print one after another (Flipcopy: a page per layer); without it,
    the one copy of `eject_start`..`eject_end`. `beep_at` is the story's START
    beep (Flipcopy: copier.py's one timeline passes it); without it, just after
    the lid settles, as before."""
    total = np.zeros(int(seconds * SR))
    # paper: the flip rustle, then it lands on the glass
    place(total, paper_swoosh(0.7, 1200, 8000), land - 0.9, 0.5)
    place(total, click(1800, 0.006, body=240), land, 0.35)
    # lid: swing, hit, a small bounce, settle
    place(total, paper_swoosh(0.5, 300, 2500), lid_start, 0.25)           # air under the lid
    place(total, mix(thud(80, 44, 0.25) * 0.9, click(2400, 0.005, body=180)), lid_hit, 0.9)
    place(total, click(2600, 0.004, body=200), lid_bounce, 0.35)
    place(total, click(2000, 0.003), lid_settle, 0.15)
    # START beep, the machine wakes (fan), lamp on
    place(total, beep(), lid_settle + 0.12 if beep_at is None else beep_at, 0.5)
    fan_start = t0 - 0.35
    f = fan(seconds - fan_start)
    ramp = np.clip((t_axis(seconds - fan_start) - 0.0) / 0.6, 0, 1) * np.clip((seconds - fan_start - t_axis(seconds - fan_start)) / 1.6, 0, 1)
    place(total, f * ramp, fan_start, 0.35)
    place(total, lamp_on(), t0 - 0.12, 0.5)
    # the scan: fast passes, a reversal click at each end
    for i in range(passes):
        place(total, scan_pass(per), t0 + i * per, 0.9)
    # carriage returns home, slower
    n = int(0.5 * SR)
    x = np.linspace(0, 1, n)
    place(total, stepper(np.clip(np.minimum(x / 0.2, (1 - x) / 0.2), 0, 1) * 0.6, 420), t0 + passes * per, 0.6)
    # each copy: rollers pull it through, it slides out, taps the tray (or the page below)
    for start, end in (ejects or [(eject_start, eject_end)]):
        place(total, rollers(end - start), start, 0.7)
        place(total, paper_swoosh(0.45, 1800, 10000), end - 0.55, 0.6)
        place(total, click(1500, 0.008, body=160), end - 0.05, 0.45)
    return master(total)

def one_shots(out_dir):
    files = {
        "sfx_place.wav": master(np.concatenate([paper_swoosh(0.8, 1200, 8000)[:int(0.9 * SR)], np.zeros(int(0.1 * SR))]) + 0),
        "sfx_lid_close.wav": None,
        "sfx_beep.wav": master(beep(), -6),
        "sfx_scan_start.wav": master(mix(lamp_on(0.4), stepper(np.linspace(0, 1, int(0.4 * SR)), 520) * 0.6), -3),
        "sfx_scan_pass.wav": master(scan_pass(0.42), -2),
        "sfx_eject.wav": None,
        "sfx_dotmatrix_print.wav": master(dotmatrix(2.6, 46), -2),
    }
    lid = np.zeros(int(0.9 * SR))
    place(lid, paper_swoosh(0.45, 300, 2500), 0.0, 0.3)
    place(lid, mix(thud(80, 44, 0.25) * 0.9, click(2400, 0.005, body=180)), 0.5, 1.0)
    place(lid, click(2600, 0.004, body=200), 0.63, 0.35)
    files["sfx_lid_close.wav"] = master(lid)
    ej = np.zeros(int(1.7 * SR))
    place(ej, rollers(1.5), 0.0, 0.7)
    place(ej, paper_swoosh(0.45, 1800, 10000), 1.0, 0.6)
    place(ej, click(1500, 0.008, body=160), 1.5, 0.45)
    files["sfx_eject.wav"] = master(ej)
    return {name: write_wav(os.path.join(out_dir, name), x) for name, x in files.items()}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else os.path.join(os.path.expanduser("~"), "Desktop", "freally_renders", "sfx")
    write_wav(os.path.join(out, "copier_story.wav"), story())
    for p in one_shots(out).values():
        print("wrote", p)
    print("FREALLY_FX_DONE", out)
