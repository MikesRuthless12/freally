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

The screensavers' F (TASK-077C) comes the same way from the F the wallpaper
script cut from the master (renders/os/wallpaper-f/final/f_cut.png: the glass
gone, its glow made again from the shape): `saver_f`, 128 px wide.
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
F_CUT = arg("--f-cut", os.path.join(HERE, "..", "renders", "os", "wallpaper-f", "final", "f_cut.png"))
SAVER_W = 128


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


def shrink(path, w_out, h_out):
    """The picture at `path`, area-averaged to w_out x h_out in linear light,
    alpha premultiplied; as (h, w, 4) sRGB floats, rows bottom-up."""
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"  # the stored values, as stored
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float64).reshape(h, w, 4)
    rgb, alpha = srgb_to_linear(px[..., :3]), px[..., 3:4]
    pre = np.concatenate([rgb * alpha, alpha], axis=2)
    wy, wx = weights(h, h_out), weights(w, w_out)
    # Rows, then columns: two matrix products.
    rows = (wy @ pre.reshape(h, w * 4)).reshape(h_out, w, 4)
    small = np.einsum("pj,ojc->opc", wx, rows, optimize=True)
    a = small[..., 3:4]
    colour = np.where(a > 1e-6, small[..., :3] / np.maximum(a, 1e-6), 0.0)
    return px, np.concatenate([linear_to_srgb(colour), np.clip(a, 0.0, 1.0)], axis=2)


def write(name, out):
    h_out, w_out = out.shape[:2]
    for variant in ("dark", "light"):
        path = os.path.join(OUT, variant, name + ".png")
        o = bpy.data.images.new(f"{name}_{variant}", w_out, h_out, alpha=True)
        o.colorspace_settings.name = "Non-Color"
        o.pixels = out.astype(np.float32).ravel().tolist()
        o.filepath_raw = path
        o.file_format = "PNG"
        o.save()


n = PX * SCALE
px, out = shrink(MASTER, n, n)
write("mark", out)
fimg = bpy.data.images.load(F_CUT)
fw, fh = fimg.size
saver_h = round(SAVER_W * fh / fw)
_, fout = shrink(F_CUT, SAVER_W * SCALE, saver_h * SCALE)
write("saver_f", fout)

meta_path = os.path.join(OUT, "os.json")
with open(meta_path) as f:
    meta = json.load(f)
meta.setdefault("pieces", {})["mark"] = {"w": PX, "h": PX, "scale": SCALE, "slice": [0, 0, 0, 0]}
meta["pieces"]["saver_f"] = {"w": SAVER_W, "h": saver_h, "scale": SCALE, "slice": [0, 0, 0, 0]}
with open(meta_path, "w") as f:
    json.dump(meta, f, indent=2, sort_keys=True)
# The check: the mark's mean (raw, alpha-weighted) against the master's.
mean = lambda p: (p[..., :3] * p[..., 3:4]).sum(axis=(0, 1)) / max(p[..., 3].sum(), 1e-9)
print("OS_MARK_DONE master", np.round(mean(px), 3), "mark", np.round(mean(out), 3))
