"""
Freally OS - the OS's own mark  (Blender 4.2 LTS+; numpy, no render)
====================================================================

The owner, 2026-11-18 (Freally OS, TASK-077A): the Freally icon "becomes the
OS's own mark where it shows one (the launcher's header), 1x/2x/3x, both
themes".

The mark is the owner's master, whole (`Freally OS/images/freally-icon.png`:
the green F with three people on black glass), never redrawn: area-averaged
down to the OS set's render scale (4 x 28 px = 112 px square), in linear light
with its alpha premultiplied, so its edge and glow stay what they are. The
same tile serves both themes (its black glass is its own).

Run (headless; the Store build runs through its launcher):
  blender -b --factory-startup --python os_mark.py -- [--master <png>] [--px 28]
Writes renders/os/{dark,light}/mark.png and the `mark` piece in renders/os/os.json.
"""

import bpy, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "renders", "os")
SCALE = 4


def arg(name, default):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return argv[argv.index(name) + 1] if name in argv else default


MASTER = arg("--master", os.path.join(HERE, "..", "..", "Freally OS", "images", "freally-icon.png"))
PX = int(arg("--px", "28"))


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def weights(n_in, n_out):
    """Each output pixel's share of each input pixel: exact area overlap."""
    r = n_in / n_out
    w = np.zeros((n_out, n_in), dtype=np.float64)
    for o in range(n_out):
        a, b = o * r, (o + 1) * r
        for i in range(int(a), min(n_in, int(np.ceil(b)))):
            w[o, i] = max(0.0, min(b, i + 1) - max(a, i))
        w[o] /= w[o].sum()
    return w


img = bpy.data.images.load(MASTER)
img.colorspace_settings.name = "Non-Color"  # the stored values, as stored
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float64).reshape(h, w, 4)
rgb, alpha = srgb_to_linear(px[..., :3]), px[..., 3:4]
pre = np.concatenate([rgb * alpha, alpha], axis=2)
n = PX * SCALE
wy, wx = weights(h, n), weights(w, n)
small = np.einsum("oi,ijc,pj->opc", wy, pre, wx)
a = small[..., 3:4]
colour = np.where(a > 1e-6, small[..., :3] / np.maximum(a, 1e-6), 0.0)
out = np.concatenate([linear_to_srgb(colour), np.clip(a, 0.0, 1.0)], axis=2)

for variant in ("dark", "light"):
    path = os.path.join(OUT, variant, "mark.png")
    o = bpy.data.images.new(f"mark_{variant}", n, n, alpha=True)
    o.colorspace_settings.name = "Non-Color"
    o.pixels = out.astype(np.float32).ravel().tolist()
    o.filepath_raw = path
    o.file_format = "PNG"
    o.save()
    print("OS_MARK", variant, path, n, "px")

meta_path = os.path.join(OUT, "os.json")
with open(meta_path) as f:
    meta = json.load(f)
meta.setdefault("pieces", {})["mark"] = {"w": PX, "h": PX, "scale": SCALE, "slice": [0, 0, 0, 0]}
with open(meta_path, "w") as f:
    json.dump(meta, f, indent=2, sort_keys=True)
# The check: the mark's mean (raw, alpha-weighted) against the master's.
mean = lambda p: (p[..., :3] * p[..., 3:4]).sum(axis=(0, 1)) / max(p[..., 3].sum(), 1e-9)
print("OS_MARK_DONE master", np.round(mean(px), 3), "mark", np.round(mean(out), 3))
