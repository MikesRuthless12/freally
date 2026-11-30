"""
Freally OS - the green-F wallpapers  (Blender 4.2 LTS+)
=======================================================

The owner, 2026-11-18 (Freally OS roadmap, instruction 20 and TASK-077B):
"the image for this icon for this project is here ... and that is the same type
of green F that I want to use for the background for wallpaper with other things
going on around it". Four looks for him to choose from, dark and light:

  circuit     Circuit light: the F glowing on black glass, thin green traces
              running out from it to the screen's edges, pulses of light on them.
  studio      Studio wall + F: the dark tile wall (os.py's) with the F lit in
              the middle, its glow spilling across the tiles.
  orbit       Orbit: the F floating in space, thin rings of light and sparks
              circling it, passing in front of it and behind it.
  connected   Connected: the F in the middle, glowing lines and nodes reaching
              out to small groups of people around it.

⛔ The F is the owner's own: it is cut from his master (`Freally OS/images/
freally-icon.png`, the green F with three people on black glass), never redrawn.
The cut keeps every pixel of the F and its glow; only the black glass around it
becomes transparent (alpha from how green a pixel is, the colour un-premultiplied,
so over black it is the master exactly).

Run (headless; the Store build runs through its launcher):
  blender -b --factory-startup --python os_wallpaper_f.py -- --variant dark
  options: --variant dark|light  --looks circuit,studio,orbit,connected
           --scale 1 (1280x800) | 2 (2560x1600)  --samples 64  --gpu  --out <dir>
Writes <out>/<variant>/<look>.png and <out>/render.log.
  --default studio   also makes that look the OS's wallpaper: renders/os/<variant>/wallpaper.png
                     (the owner's pick, 2026-11-18: "2. Studio wall + F"; the plain wall
                     it replaces is kept once in <out>/plain-studio-wall/<variant>.png)
"""

import bpy, bmesh, math, os, sys, random, shutil, traceback
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    if "--" + name in ARGS:
        i = ARGS.index("--" + name)
        return True if i + 1 >= len(ARGS) or ARGS[i + 1].startswith("--") else ARGS[i + 1]
    return default


HERE = os.path.dirname(os.path.abspath(__file__))
VARIANT = str(arg("variant", "dark"))
DARK = VARIANT == "dark"
ROOT_OUT = os.path.abspath(arg("out", os.path.join(HERE, "..", "renders", "os", "wallpaper-f")))
OUT = os.path.join(ROOT_OUT, VARIANT)
SCALE = int(arg("scale", 1))
SAMPLES = int(arg("samples", 64))
USE_GPU = bool(arg("gpu", False))
LOOKS = str(arg("looks", "circuit,studio,orbit,connected")).split(",")
MASTER = os.path.abspath(arg("master", os.path.join(HERE, "..", "..", "Freally OS", "images", "freally-icon.png")))
W1, H1 = 1280, 800          # the wallpaper at 1x; the scene is 16 x 10 units
ACCENT = "79d920"
LOG = os.path.join(ROOT_OUT, "render.log")
DEFAULT = str(arg("default", ""))
OS_RENDERS = os.path.abspath(os.path.join(HERE, "..", "renders", "os", VARIANT))


def log(*a):
    os.makedirs(ROOT_OUT, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(" ".join(str(x) for x in a) + "\n")


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)


# ------------------------------------------------------------------ the cut

def cut(master, x0, x1, t0, t1, exclude=None, name="cut"):
    """The master's pixels inside columns x0..x1 and rows t0..t1 (counted from
    the top), the black glass made transparent. `exclude(x, t)` drops pixels."""
    import numpy as np
    W, H = master.size
    px = np.empty(W * H * 4, dtype=np.float32)
    master.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)                       # rows bottom-up
    b0, b1 = H - 1 - t1, H - 1 - t0                # the same rows, bottom-up
    sub = px[b0:b1 + 1, x0:x1 + 1, :].copy()
    rgb = sub[..., :3] * sub[..., 3:4]             # over black, as the master shows
    # the solid shape: the master's own pixels wherever green clearly leads
    lead = rgb[..., 1] - np.maximum(rgb[..., 0] * 0.35, rgb[..., 2])
    core = np.clip((lead - 0.16) / 0.12, 0.0, 1.0)
    if exclude is not None:
        ys, xs = np.mgrid[b0:b1 + 1, x0:x1 + 1]
        core[exclude(xs, H - 1 - ys)] = 0.0
    col = np.where(core[..., None] > 1e-4, np.clip(rgb / np.maximum(core[..., None], 1e-4), 0, 1), 0)
    # its glow, made again from the shape (the master's own is noisy where it
    # meets the black, and the people sit inside it): a soft green halo
    pad = 48
    h0, w0 = core.shape
    big = np.zeros((h0 + 2 * pad, w0 + 2 * pad), dtype=np.float32)
    big[pad:pad + h0, pad:pad + w0] = core

    def box_blur(a, r):
        k = 2 * r + 1
        c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode="edge"), axis=1)
        a = (c[:, k:] - c[:, :-k]) / k
        c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode="edge"), axis=0)
        return (c[k:, :] - c[:-k, :]) / k

    glow = big
    for _ in range(3):
        glow = box_blur(glow, 9)
    glow = np.clip(glow * 0.85, 0.0, 0.85)
    gcol = np.array([0.18, 0.86, 0.04], dtype=np.float32)   # the master's halo green
    C = np.zeros((h0 + 2 * pad, w0 + 2 * pad, 3), dtype=np.float32)
    A = np.zeros((h0 + 2 * pad, w0 + 2 * pad), dtype=np.float32)
    C[pad:pad + h0, pad:pad + w0] = col
    A[pad:pad + h0, pad:pad + w0] = core
    alpha = A + (1 - A) * glow
    colour = (C * A[..., None] + gcol * (glow * (1 - A))[..., None]) / np.maximum(alpha[..., None], 1e-4)
    out = np.concatenate([np.clip(colour, 0, 1), alpha[..., None]], axis=2).astype(np.float32)
    h, w = out.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(out.ravel())
    path = os.path.join(ROOT_OUT, name + ".png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    log("cut", name, w, h, "->", path)
    return img, w, h


def cuts():
    master = bpy.data.images.load(MASTER)
    W, H = master.size
    assert (W, H) == (1254, 1254), (W, H)
    f = cut(master, 150, 1065, 225, 965, exclude=lambda x, t: (x > 545) & (t > 665), name="f_cut")
    people = cut(master, 555, 1120, 680, 1012, name="people_cut")
    return f, people


# ------------------------------------------------------------------ the scene

def set_in(node, names, value):
    for n in ([names] if isinstance(names, str) else names):
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def principled(name, base, rough=0.4, metallic=0.0, coat=0.0):
    m, nt, out = new_material(name)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_in(p, "Base Color", base)
    set_in(p, "Roughness", rough)
    set_in(p, "Metallic", metallic)
    if coat:
        set_in(p, ["Coat Weight", "Clearcoat"], coat)
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    return m, nt, p


def emission(name, color, strength):
    m, nt, out = new_material(name)
    e = nt.nodes.new("ShaderNodeEmission")
    set_in(e, "Color", color)
    set_in(e, "Strength", strength)
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


def ink(name, color, strength):
    """A line: lit in the dark theme, a printed ink in the light one."""
    if DARK:
        return emission(name, color, strength)
    return principled(name, color, rough=0.5)[0]


def card_material(name, img, strength=1.0):
    """An image with straight alpha, shown as it is (emission 1 = its colours
    under the Standard view), transparent where the image is."""
    m, nt, out = new_material(name)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Cubic"
    tex.extension = "CLIP"
    img.alpha_mode = "STRAIGHT"
    e = nt.nodes.new("ShaderNodeEmission")
    set_in(e, "Strength", strength)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Color"], e.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def fresh_scene(name):
    sc = bpy.data.scenes.new(name)
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = W1 * SCALE, H1 * SCALE
    r.resolution_percentage = 100
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"      # the OS packs RGBA renders only
    r.image_settings.color_depth = "8"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    if USE_GPU:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    log("gpu", kind)
                    break
            except Exception:
                continue
    w = bpy.data.worlds.new(name + "World")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    set_in(bg, "Color", (0.002, 0.0025, 0.002, 1) if DARK else hex_rgba("eef1ec"))
    set_in(bg, "Strength", 1.0)
    sc.world = w
    # the only scene: a headless run renders the context's scene
    for other in list(bpy.data.scenes):
        if other != sc:
            bpy.data.scenes.remove(other)
    return sc


def link(sc, ob):
    sc.collection.objects.link(ob)
    return ob


def plane(sc, name, w, h, loc, mat):
    """A card in the XZ plane, facing the camera (-Y), UVs the right way up."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x * w / 2, 0, z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    face = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (u, v) in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    return link(sc, ob)


def box(sc, name, sx, sy, sz, loc, bevel_w=0.0, segs=4, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    if bevel_w:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel_w
        mod.segments = segs
    if mat:
        me.materials.append(mat)
    return link(sc, ob)


def sphere(sc, name, r, loc, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    return link(sc, ob)


def polyline(sc, name, pts, width, mat, cyclic=False):
    """A thin glowing line through 3D points (a curve with a round bevel)."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = width / 2
    cd.bevel_resolution = 2
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1)
    sp.use_cyclic_u = cyclic
    cd.materials.append(mat)
    return 
⟦RECOVERY: 15570 bytes of this file could not be recovered here⟧
