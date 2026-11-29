"""
Freally UI FX - The hardware set: faders, knobs, buttons  (Blender 4.2 LTS+)
===========================================================================

One scene for every Freally app's mixer hardware (Flipcopy roadmap TASK-083I;
owner instructions 53-55, 61, 62 and 74: "VERY REALISTIC" faders, every knob,
and the command buttons with a pressed effect - in the style of Freally
Oscillate's mixer, at FL Studio's level of realism, never its look). Built in a
NEW scene - it never touches your open one - and rendered as layers on
transparent film, so each app's ground shows through and its code moves them:

  fader_track.png       the long-throw fader's metal plate: a recessed slot,
                        two screws, and the dB scale printed beside it
  fader_cap.png         the sculpted cap alone (the code slides it): a pro
                        console's long-throw cap - light gray, narrow across
                        the slot and long along it, a saddle of two ridged
                        finger rests round a white index line (owner,
                        2026-10-06: "gray and thin in width and longer in
                        height ... like the ones in FL Studio")
  fader_cap_shadow.png  the cap's soft shadow on the plate (it moves with the cap)
  knob_atlas.png        a console knob's body: 16 frames over ONE knurl period
                        (the lights stay fixed, as under a real lamp). The
                        SAME knob in both variants - a brushed-silver cap on a
                        dark body - since 2026-10-10 (KNOB_AS_LIGHT below)
  knob_pointer.png      the knob's lime indicator line alone (rotated in CSS)
  knob_shadow.png       the knob's contact shadow
  button_atlas.png      a command key: rest, hover, then the press - the cap
                        travels down, its shadow tightens, a light ring blooms
                        from where it was struck - as frames (9-sliced in CSS)
  toggle_atlas.png      a square key with an LED window: off, on, and pressed
  slider_thumb.png      a horizontal slider's thumb: a gray satin pill with grip
                        grooves (the fader cap's finish) - owner, 2026-10-06.
                        Its shadow is the page's (a box shadow on the pill):
                        a rendered one's frame would keep the thumb short of
                        the groove's ends
  switch_track_on.png   an on/off switch: a recessed pill, lit in the accent,
  switch_track_off.png  or dark (charcoal; light gray in the light variant),
  switch_knob.png       and the round knob that slides along it, with its
                        shadow (switch_knob_shadow.png) - owner, 2026-10-06.
                        ON and OFF are the page's words, so they translate
  hardware.json         every size, anchor, travel and scale mark the code reads

Every PNG also gets a WebP beside it (alpha kept): the apps ship the WebPs.

The fader law is Freally Oscillate's (src/state/mixer.ts): linear in dB from
MIN_DB (-96) to MAX_DB (+6), so unity sits at 96/102 of the travel. The printed
marks (+6, 0, -10 ... -60, -inf) sit exactly where that law puts them, and the
JSON records each one's pixel row - the art and the code share one table.

Run from a terminal:
  blender -b --factory-startup --python fader.py -- --out <dir> [--variant dark|light]
          [--bg 090c09] [--accent 79d920] [--samples 64] [--gpu]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector

# ----------------------------------------------------------------- settings
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    if "--" + name in ARGS:
        i = ARGS.index("--" + name)
        return True if i + 1 >= len(ARGS) or ARGS[i + 1].startswith("--") else ARGS[i + 1]
    return default

OUT     = os.path.abspath(arg("out", os.path.join(os.path.expanduser("~"), "Desktop", "freally_renders", "hardware")))
VARIANT = str(arg("variant", "dark"))
BG      = str(arg("bg", "090c09" if VARIANT == "dark" else "eef1ec")).lstrip("#")
ACCENT  = str(arg("accent", "79d920")).lstrip("#")
SAMPLES = int(arg("samples", 64))
USE_GPU = bool(arg("gpu", False))
ONLY    = str(arg("only", "")).split(",") if arg("only", "") else []

# the fader law (Freally Oscillate's): linear in dB
MIN_DB, MAX_DB = -96.0, 6.0
MARKS = [6, 0, -10, -20, -30, -40, -60, None]     # None: the bottom, -inf
PX_PER_UNIT = 300                                   # every fader layer: one scale
TRAVEL = 2.0                                        # the cap's centre moves 2.0 units
KNOB_PX = 256
KNOB_KNURLS = 40
KNOB_FRAMES = 16
BUTTON_PX_PER_UNIT = 200
BUTTON_PRESS_FRAMES = 6
TOGGLE_PX = 128

DARK = VARIANT == "dark"

# ----------------------------------------------------------------- helpers
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

def set_in(node, names, value):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return node.inputs[n]
    raise KeyError(f"{node.name}: none of {names}")

def sock(node, names):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            return node.inputs[n]
    raise KeyError(names)

def new_material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out

def fresh_scene(name, w, h):
    old = bpy.data.scenes.get(name)
    if old:
        for o in list(old.collection.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.scenes.remove(old)
    sc = bpy.data.scenes.new(name)
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = int(w), int(h)
    r.resolution_percentage = 100
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    sc.cycles.samples = SAMPLES
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    if USE_GPU:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                try:
                    prefs.compute_device_type = kind
                    prefs.get_devices()
                    if any(d.type == kind for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = True
                        sc.cycles.device = "GPU"
                        break
                except Exception:
                    continue
        except Exception:
            pass
    world(sc)
    return sc

def world(sc, dark=None, bg_hex=None):
    """A dark studio, tinted by the app's ground, so reflections agree with it.
    `dark` and `bg_hex` default to the variant's; the knob passes the light
    studio's in both variants (see KNOB_AS_LIGHT)."""
    dark = DARK if dark is None else dark
    w = bpy.data.worlds.new("FX_HardwareWorld")
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ground = hex_rgba(BG if bg_hex is None else bg_hex)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = ground
    ramp.color_ramp.elements[1].position = 0.95
    sky = 0.05 if dark else 0.55
    ramp.color_ramp.elements[1].color = (sky, sky, sky * 1.05, 1)
    mr = nt.nodes.new("ShaderNodeMapRange")
    set_in(mr, "From Min", -1.0)
    set_in(mr, "From Max", 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], sock(mr, "Value"))
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], sock(bg, "Color"))
    set_in(bg, "Strength", 1.0)
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sc.world = w

def link(sc, obj, parent=None):
    sc.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)

def box(name, sx, sy, sz, x=0.0, y=0.0, z=0.0):
    """A box from (x - sx/2, y - sy/2, z) to (x + sx/2, y + sy/2, z + sz)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x + v.co.x * sx
        v.co.y = y + v.co.y * sy
        v.co.z = z + (v.co.z + 0.5) * sz
    return mesh_obj(name, bm)

def rounded_rect(w, h, r, n=10):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def circle(r, n=192):
    return [(r * math.cos(i / n * 2 * math.pi), r * math.sin(i / n * 2 * math.pi)) for i in range(n)]

def prism(name, pts, z0, z1, sharp_deg=25):
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp_deg):
            e.smooth = False
    return mesh_obj(name, bm)

def bevel(obj, width, segments=4, angle=30):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    try:
        m.harden_normals = True
    except Exception:
        pass
    return m

def boolean_cut(obj, cutter):
    m = obj.modifiers.new("Cut", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cutter
    cutter.hide_render = True
    cutter.hide_viewport = True
    return m

def area_light(sc, name, loc, target, size, watts, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size = size
    ld.energy = watts
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return link(sc, ob)

def studio_lights(sc, scale=1.0):
    """A big soft key from the top-left (shadows fall down and right), a cool
    kicker, and a soft top light hidden from reflections."""
    area_light(sc, "Key", (-3.2 * scale, 3.6 * scale, 4.0 * scale), (0, 0, 0), 2.2 * scale, 1500 * scale * scale)
    area_light(sc, "Kicker", (3.0 * scale, -3.2 * scale, 2.6 * scale), (0, 0, 0), 1.4 * scale, 380 * scale * scale, (0.85, 0.9, 1.0))
    top = area_light(sc, "Top", (0, 0, 7.0 * scale), (0, 0, 0), 6.0 * scale, 260 * scale * scale)
    top.visible_glossy = False

def ortho_cam(sc, width_units, height_units):
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(width_units, height_units)
    sc.render.resolution_x = int(round(width_units * sc["ppu"]))
    sc.render.resolution_y = int(round(height_units * sc["ppu"]))
    cam = link(sc, bpy.data.objects.new("Cam", cd))
    cam.location = (0, 0, 10)
    sc.camera = cam
    return cam

def tilt(cam, degrees):
    """Look from a little in front, as from the chair: a key's travel then
    reads as a shift down the frame (an ortho camera keeps every size true)."""
    a = math.radians(degrees)
    cam.location = (0, -10 * math.sin(a), 10 * math.cos(a))
    cam.rotation_euler = (a, 0, 0)

def band(name, outer_w, outer_h, outer_r, inner_w, inner_h, inner_r, z0, z1):
    """A rounded-rectangle ring: the outline of light a press blooms into."""
    ring = prism(name, rounded_rect(outer_w, outer_h, outer_r), z0, z1)
    hole = prism(name + "Hole", rounded_rect(inner_w, inner_h, inner_r), z0 - 0.05, z1 + 0.05)
    return ring, hole

def world_light(sc, strength):
    """The world's own light: off while a shadow is caught, so the catcher
    records the lamps' shadow alone and never a haze from the sky."""
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    set_in(bg, "Strength", strength)

def shadow_catcher(sc, size=6.0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size)
    floor = link(sc, mesh_obj("ShadowCatcher", bm))
    floor.is_shadow_catcher = True
    return floor

def render_to(sc, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return path

def to_webp(sc, png_path, quality=92):
    img = bpy.data.images.load(png_path, check_existing=False)
    st = sc.render.image_settings
    old = (st.file_format, st.quality)
    st.file_format, st.quality = "WEBP", quality
    out = os.path.splitext(png_path)[0] + ".webp"
    img.save_render(out, scene=sc)
    st.file_format, st.quality = old
    bpy.data.images.remove(img)
    return out

def pack_atlas(paths, cols, out_path):
    import numpy as np
    frames = []
    for p in paths:
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        a = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        frames.append(a.reshape(h, w, 4)[::-1])
        bpy.data.images.remove(img)
    h, w = frames[0].shape[:2]
    rows = math.ceil(len(frames) / cols)
    atlas = np.zeros((rows * h, cols * w, 4), dtype=np.float32)
    for k, f in enumerate(frames):
        r, c = divmod(k, cols)
        atlas[r * h:(r + 1) * h, c * w:(c + 1) * w] = f
    img = bpy.data.images.new("atlas", cols * w, rows * h, alpha=True)
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(atlas[::-1].ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return rows, w, h

# ----------------------------------------------------------------- materials
def principled(name, base, metallic=0.0, rough=0.4, aniso=0.0, radial=False, coat=0.0):
    m, nt, out = new_material(name)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_in(p, "Base Color", base)
    set_in(p, "Metallic", metallic)
    set_in(p, "Roughness", rough)
    if aniso:
        set_in(p, ["Anisotropic"], aniso)
        tan = nt.nodes.new("ShaderNodeTangent")
        tan.direction_type = "RADIAL"
        tan.axis = "Z" if radial else "X"
        nt.links.new(tan.outputs["Tangent"], sock(p, "Tangent"))
    if coat:
        try:
            set_in(p, ["Coat Weight", "Clearcoat"], coat)
        except KeyError:
            pass
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    return m, nt, p

def mat_plate():
    """Brushed, anodized aluminium: the console's faceplate, grained along the travel."""
    tone = (0.035, 0.037, 0.04, 1) if DARK else (0.42, 0.44, 0.46, 1)
    m, nt, p = principled("FX_Plate", tone, metallic=1.0, rough=0.34, aniso=0.75)
    # fine linear brushing: noise stretched along Y -> bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (900.0, 6.0, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    set_in(noise, "Scale", 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    set_in(bump, "Strength", 0.05)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], sock(bump, "Height"))
    nt.links.new(bump.outputs["Normal"], sock(p, "Normal"))
    return m

def mat_slot():
    return principled("FX_Slot", (0.004, 0.004, 0.005, 1), rough=0.75)[0]

def mat_screw():
    return principled("FX_Screw", (0.5, 0.5, 0.52, 1), metallic=1.0, rough=0.28, aniso=0.6, radial=True)[0]

def mat_print():
    """The scale's printing: a matte ink, light on the dark plate, dark on the light."""
    ink = (0.62, 0.64, 0.6, 1) if DARK else (0.006, 0.007, 0.008, 1)
    return principled("FX_Ink", ink, rough=0.6)[0]

def mat_unity():
    return mat_emissive("FX_UnityInk", hex_rgba(ACCENT), 0.6)

def mat_cap_body():
    """The cap: a light-gray satin polymer under a thin lacquer, finely brushed
    across the slot. The same physical cap in every room: its flat facets each
    take the lamps at their own angle, and so draw a real cap's bands of light."""
    m, nt, p = principled("FX_CapBody", (0.085, 0.087, 0.092, 1), rough=0.42, coat=0.6)
    set_in(p, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 900.0, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    set_in(noise, "Scale", 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    set_in(bump, "Strength", 0.03)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], sock(bump, "Height"))
    nt.links.new(bump.outputs["Normal"], sock(p, "Normal"))
    return m

def mat_cap_groove():
    return principled("FX_CapGroove", (0.008, 0.008, 0.009, 1), rough=0.6)[0]

def mat_emissive(name, rgba, strength):
    m, nt, out = new_material(name)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_in(p, "Base Color", rgba)
    set_in(p, "Roughness", 0.35)
    set_in(p, ["Emission Color", "Emission"], rgba)
    set_in(p, "Emission Strength", strength)
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    return m

# ONE KNOB IN BOTH VARIANTS (owner, 2026-10-10: "ensure that the dark mode knobs
# look exactly like the light mode knobs but in dark mode ... it's for all apps").
# The dark variant's black body under a black cap read as one flat black disc,
# where the light knob is a brushed-silver cap framed by its dark body. So the
# knob is rendered the light way in BOTH variants: its materials and its studio
# (the light ground and sky its metal reflects) never follow VARIANT. Everything
# else in the set still does. renders/hardware/dark/knob_* are therefore the
# light render's bytes.
KNOB_AS_LIGHT = True
LIGHT_BG = "eef1ec"

def mat_knob():
    dark = DARK and not KNOB_AS_LIGHT
    tone = (0.03, 0.031, 0.034, 1) if dark else (0.2, 0.205, 0.21, 1)
    return principled("FX_KnobBody", tone, metallic=1.0, rough=0.3, aniso=0.85, radial=True)[0]

def mat_knob_cap():
    dark = DARK and not KNOB_AS_LIGHT
    tone = (0.07, 0.072, 0.078, 1) if dark else (0.62, 0.63, 0.65, 1)
    return principled("FX_KnobCap", tone, metallic=1.0, rough=0.24, aniso=0.9, radial=True)[0]

def mat_key():
    """A command key's cap: a soft-touch, slightly glossy polymer."""
    # light: a gray the lamps leave gray (0.36 rendered as flat white, 2026-10-06)
    tone = (0.012, 0.013, 0.014, 1) if DARK else (0.14, 0.145, 0.15, 1)
    return principled("FX_Key", tone, rough=0.52, coat=0.12)[0]

def mat_key_bezel():
    tone = (0.006, 0.006, 0.007, 1) if DARK else (0.11, 0.115, 0.12, 1)
    return principled("FX_KeyBezel", tone, metallic=0.7, rough=0.34)[0]

# ----------------------------------------------------------------- text
def text_obj(sc, name, body, size, x, y, z, align="RIGHT", mat=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = 0.0008
    ob = bpy.data.objects.new(name, cu)
    ob.location = (x, y, z)
    if mat:
        cu.materials.append(mat)
    return link(sc, ob)

# ----------------------------------------------------------------- the fader
PLATE_W, PLATE_H, PLATE_T = 0.5, 2.78, 0.05        # the screws clear the cap at both ends
SLOT_W, SLOT_L = 0.05, TRAVEL + 0.12
CAP_W, CAP_L = 0.22, 0.46                           # across the slot, along the travel
CAP_BASE, CAP_END, CAP_MID = 0.02, 0.21, 0.135      # its foot, its finger rests, the saddle's low
CAP_RIDGES = 6                                      # flat facets on each rest: the bands of light
CAP_GROOVE = 0.026                                  # the index groove between the rests

def db_at(t):
    return MIN_DB + t * (MAX_DB - MIN_DB)

def t_of(db):
    return (db - MIN_DB) / (MAX_DB - MIN_DB)

def build_track(sc):
    plate = link(sc, box("Plate", PLATE_W, PLATE_H, PLATE_T, z=-PLATE_T))
    plate.data.materials.append(mat_plate())
    bevel(plate, 0.012, 4, 30)
    cutter = link(sc, box("SlotCut", SLOT_W, SLOT_L, 0.2, x=0.06, z=-0.12))
    boolean_cut(plate, cutter)
    slot = link(sc, box("SlotFloor", SLOT_W, SLOT_L, 0.004, x=0.06, z=-PLATE_T + 0.01))
    slot.data.materials.append(mat_slot())
    # the stem's guide rails, glinting in the slot
    for side in (-1, 1):
        rail = link(sc, box("Rail", 0.006, SLOT_L - 0.02, 0.01, x=0.06 + side * (SLOT_W / 2 - 0.006), z=-PLATE_T + 0.012))
        rail.data.materials.append(mat_screw())
    # two screws, cross-head
    for y in (PLATE_H / 2 - 0.09, -PLATE_H / 2 + 0.09):
        head = link(sc, prism("Screw", circle(0.04, 64), 0.0, 0.014))
        head.location = (0.06, y, 0)
        head.data.materials.append(mat_screw())
        bevel(head, 0.006, 3, 20)
        for ang in (0, 90):
            groove = link(sc, box("ScrewCut", 0.012, 0.06, 0.03, z=0.004))
            groove.location = (0.06, y, 0)
            groove.rotation_euler.z = math.radians(ang)
            boolean_cut(head, groove)
    # the scale: a tick and its number for each mark, at the law's own place
    ink, unity = mat_print(), mat_unity()
    marks = []
    for db in MARKS:
        t = 0.0 if db is None else t_of(db)
        y = -TRAVEL / 2 + t * TRAVEL
        is_unity = db == 0
        tick_len = 0.09 if (db is None or db % 10 == 0 or db == 6) else 0.05
        tick = link(sc, box("Tick", tick_len, 0.008 if not is_unity else 0.012, 0.002, x=-0.07 - tick_len / 2 + 0.035, y=y, z=0.0))
        tick.data.materials.append(unity if is_unity else ink)
        label = "-∞" if db is None else (f"+{db}" if db > 0 else str(db))
        text_obj(sc, "Mark", label, 0.06, -0.135, y, 0.001, "RIGHT", unity if is_unity else ink)
        marks.append({"db": db, "t": round(t, 6)})
    return plate, marks

def saddle(y):
    """The cap's crown at y along the travel: high at the ends, where the
    finger rests, falling in a shallow scoop to the index groove."""
    u = abs(y) / (CAP_L / 2)
    return CAP_MID + (CAP_END - CAP_MID) * u ** 1.7

def cap_profile():
    """The crown from the top end to the bottom, as (y, z): CAP_RIDGES flat
    facets on each rest with a fine notch between each, the groove between."""
    half, g = CAP_L / 2, CAP_GROOVE / 2
    notch_w, notch_d = 0.004, 0.004
    knots = [half - (half - g) * k / CAP_RIDGES for k in range(CAP_RIDGES + 1)]
    rest = [(half, saddle(half))]
    for y in knots[1:-1]:
        rest += [(y + notch_w, saddle(y + notch_w)), (y, saddle(y) - notch_d), (y - notch_w, saddle(y - notch_w))]
    rest.append((g, saddle(g)))
    floor = CAP_MID - 0.045
    groove = [(g - 0.003, floor), (-(g - 0.003), floor)]
    return rest + groove + [(-y, z) for y, z in reversed(rest)]

def build_cap(sc):
    """A long-throw cap: the saddle profile run across the slot, flat-faceted
    (the facets are the bands), its upright corners rounded, a white index
    line in the groove."""
    prof = cap_profile()
    n = len(prof)
    bm = bmesh.new()
    xs = (-CAP_W / 2, CAP_W / 2)
    top = [[bm.verts.new((x, y, z)) for y, z in prof] for x in xs]
    bot = [[bm.verts.new((x, y, CAP_BASE)) for y, _ in prof] for x in xs]
    groove = []
    for j in range(n - 1):
        crown = bm.faces.new((top[0][j], top[0][j + 1], top[1][j + 1], top[1][j]))
        if max(abs(prof[j][0]), abs(prof[j + 1][0])) <= CAP_GROOVE / 2 + 1e-9:
            groove.append(crown)                            # its walls and floor
        bm.faces.new((bot[0][j], bot[1][j], bot[1][j + 1], bot[0][j + 1]))
        for s_ in (0, 1):
            bm.faces.new((bot[s_][j], bot[s_][j + 1], top[s_][j + 1], top[s_][j]))
    for j in (0, n - 1):
        bm.faces.new((bot[0][j], bot[1][j], top[1][j], top[0][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in groove:
        f.material_index = 1
    # rounded where a hand would feel it: the upright corners most, the end
    # edges and the long crown edges a little
    weight = bm.edges.layers.float.get("bevel_weight_edge") or bm.edges.layers.float.new("bevel_weight_edge")
    def soften(a, b, w):
        bm.edges.get((a, b))[weight] = w
    for j in (0, n - 1):
        for s_ in (0, 1):
            soften(bot[s_][j], top[s_][j], 1.0)
        soften(top[0][j], top[1][j], 0.4)
    for s_ in (0, 1):
        for j in range(n - 1):
            soften(top[s_][j], top[s_][j + 1], 0.2)
    cap = link(sc, mesh_obj("Cap", bm))
    cap.data.materials.append(mat_cap_body())
    cap.data.materials.append(mat_cap_groove())
    m = bevel(cap, 0.024, 5, 30)
    m.limit_method = "WEIGHT"
    try:
        m.harden_normals = False
    except Exception:
        pass
    line = link(sc, box("CapLine", CAP_W * 0.9, 0.008, 0.003, z=CAP_MID - 0.045))
    line.data.materials.append(mat_emissive("FX_CapLine", (0.9, 0.92, 0.9, 1), 0.5))
    return cap, [line]

def cap_glints(sc):
    """Two long, thin strips over the console, seen only in the cap's lacquer:
    a ridge or two on each rest catches a bright band, as under a studio's
    strip lights. They light nothing else, so the shadow layer never sees them."""
    glints = []
    for name, y in (("GlintFar", 2.0), ("GlintNear", -1.2)):
        g = area_light(sc, name, (0, y, 3.0), (0, 0, 0), 1.0, 60)
        g.data.shape = "RECTANGLE"
        g.data.size, g.data.size_y = 3.0, 0.12
        g.visible_diffuse = False
        glints.append(g)
    return glints

def render_fader():
    out = {}
    # 1) the track
    sc = fresh_scene("FX_FaderTrack", 1, 1)
    sc["ppu"] = PX_PER_UNIT
    studio_lights(sc)
    plate, marks = build_track(sc)
    W, H = PLATE_W + 0.36, PLATE_H + 0.06      # room for the numbers on the left
    cam = ortho_cam(sc, W, H)
    cam.location.x = -0.12                       # the plate, with its scale, framed
    track = render_to(sc, os.path.join(OUT, "fader_track.png"))
    to_webp(sc, track)
    tw, th = sc.render.resolution_x, sc.render.resolution_y
    ppu = th / H
    cx = (0.06 - (cam.location.x - W / 2)) * ppu          # the slot's centre, px from the left
    to_y = lambda y: (H / 2 - y) * ppu                     # world y -> px from the top
    out["track"] = {"file": "fader_track.webp", "w": tw, "h": th}
    out["slotX"] = round(cx, 2)
    out["travel"] = {"top": round(to_y(TRAVEL / 2), 2), "bottom": round(to_y(-TRAVEL / 2), 2)}
    out["minDb"], out["maxDb"] = MIN_DB, MAX_DB
    out["marks"] = [{"db": m["db"], "y": round(to_y(-TRAVEL / 2 + m["t"] * TRAVEL), 2)} for m in marks]
    out["unity"] = round(to_y(-TRAVEL / 2 + t_of(0) * TRAVEL), 2)

    # 2) the cap alone, and 3) its shadow alone (the cap unseen, still casting)
    sc = fresh_scene("FX_FaderCap", 1, 1)
    sc["ppu"] = PX_PER_UNIT
    studio_lights(sc)
    glints = cap_glints(sc)
    cap, parts = build_cap(sc)
    floor = shadow_catcher(sc)
    floor.hide_render = True
    CW, CH = CAP_W + 0.12, CAP_L + 0.12
    ortho_cam(sc, CW, CH)
    path = render_to(sc, os.path.join(OUT, "fader_cap.png"))
    to_webp(sc, path)
    out["cap"] = {"file": "fader_cap.webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y}
    SW, SH = CAP_W + 0.5, CAP_L + 0.5
    sc.camera.data.ortho_scale = max(SW, SH)
    sc.render.resolution_x = int(round(SW * PX_PER_UNIT))
    sc.render.resolution_y = int(round(SH * PX_PER_UNIT))
    for o in [cap] + parts:
        o.visible_camera = False
    for g in glints:
        g.hide_render = True
    floor.hide_render = False
    world_light(sc, 0.0)
    path = render_to(sc, os.path.join(OUT, "fader_cap_shadow.png"))
    world_light(sc, 1.0)
    to_webp(sc, path)
    out["capShadow"] = {"file": "fader_cap_shadow.webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y}
    return out

# ----------------------------------------------------------------- the knob
def knurled(n, r_out=1.0, depth=0.035, per=12):
    pts, total = [], n * per
    for i in range(total):
        th = i / total * 2 * math.pi
        phi = (i / per) % 1.0
        r = r_out - depth * (0.5 - 0.5 * math.cos(phi * 2 * math.pi))
        pts.append((r * math.cos(th), r * math.sin(th)))
    return pts

def render_knob():
    sc = fresh_scene("FX_Knob", KNOB_PX, KNOB_PX)
    if KNOB_AS_LIGHT:
        world(sc, dark=False, bg_hex=LIGHT_BG)   # the light studio, in both variants
    studio_lights(sc)
    H = 0.42
    body = link(sc, prism("KnobBody", knurled(KNOB_KNURLS), 0.0, H))
    body.data.materials.append(mat_knob())
    bevel(body, 0.04, 5, 28)
    skirt = link(sc, prism("Skirt", circle(1.12, 192), 0.0, 0.06), body)
    skirt.data.materials.append(mat_knob())
    bevel(skirt, 0.02, 3, 30)
    cap = link(sc, prism("Cap", circle(0.8, 192), H - 0.01, H + 0.05), body)
    cap.data.materials.append(mat_knob_cap())
    bevel(cap, 0.025, 4, 30)
    pointer = link(sc, box("Pointer", 0.07, 0.62, 0.012, y=0.46, z=H + 0.05))
    pointer.data.materials.append(mat_emissive("FX_KnobPointer", hex_rgba(ACCENT), 0.55))
    floor = shadow_catcher(sc)
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2.8
    cam = link(sc, bpy.data.objects.new("Cam", cd))
    cam.location = (0, 0, 10)
    sc.camera = cam
    kids = [body] + list(body.children)
    period = 360.0 / KNOB_KNURLS
    step = period / KNOB_FRAMES
    pointer.hide_render = True
    floor.hide_render = True
    frames = []
    for k in range(KNOB_FRAMES):
        body.rotation_euler.z = -math.radians(k * step)
        frames.append(render_to(sc, os.path.join(OUT, "frames", f"knob_{k:02d}.png")))
    body.rotation_euler.z = 0.0
    for o in kids:
        o.visible_camera = False
    pointer.hide_render = False
    pointer_png = render_to(sc, os.path.join(OUT, "knob_pointer.png"))
    pointer.hide_render = True
    floor.hide_render = False
    world_light(sc, 0.0)
    shadow_png = render_to(sc, os.path.join(OUT, "knob_shadow.png"))
    world_light(sc, 1.0)
    for o in kids:
        o.visible_camera = True
    rows, fw, fh = pack_atlas(frames, 4, os.path.join(OUT, "knob_atlas.png"))
    for p in (os.path.join(OUT, "knob_atlas.png"), pointer_png, shadow_png):
        to_webp(sc, p)
    return {
        "atlas": "knob_atlas.webp", "pointer": "knob_pointer.webp", "shadow": "knob_shadow.webp",
        "frames": KNOB_FRAMES, "cols": 4, "rows": rows, "framePx": KNOB_PX,
        "periodDeg": period, "stepDeg": step, "frameDirection": "clockwise",
        # the visible knob's diameter, as a share of the frame (skirt 2.24 of 2.8)
        "bodyShare": round(2.24 / 2.8, 4),
    }

# ----------------------------------------------------------------- the button
KEY_W, KEY_H, KEY_T = 1.6, 0.5, 0.12

def render_button():
    sc = fresh_scene("FX_Button", 1, 1)
    sc["ppu"] = BUTTON_PX_PER_UNIT
    studio_lights(sc, 0.6)
    bezel = link(sc, prism("Bezel", rounded_rect(KEY_W + 0.08, KEY_H + 0.08, 0.1), -0.02, 0.02))
    bezel.data.materials.append(mat_key_bezel())
    bevel(bezel, 0.012, 3, 30)
    key = link(sc, prism("Key", rounded_rect(KEY_W, KEY_H, 0.08), 0.0, KEY_T))
    key.data.materials.append(mat_key())
    bevel(key, 0.035, 5, 25)
    # the bloom: a ring of light in the gap round the cap, struck from the centre
    ring_mat = mat_emissive("FX_Bloom", hex_rgba(ACCENT), 0.0)
    ring, hole = band("Bloom", KEY_W + 0.07, KEY_H + 0.07, 0.11, KEY_W + 0.01, KEY_H + 0.01, 0.085, 0.02, 0.026)
    link(sc, ring)
    link(sc, hole)
    boolean_cut(ring, hole)
    ring.data.materials.append(ring_mat)
    em = next(n for n in ring_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    floor = shadow_catcher(sc)
    # on a light ground the kicker's faint second shadow shows as a box at the
    # frame's edge: the key light alone casts it there (the dark renders are as they were)
    key_shadow_only(sc, not DARK)
    W, H = KEY_W + 0.4, KEY_H + 0.4
    tilt(ortho_cam(sc, W, H), 24)
    frames, names = [], []
    def shot(name, travel, glow, key_light=1.0):
        key.location.z = -travel
        squash = 1.0 - travel * 0.25
        key.scale = (squash, squash, 1.0)
        set_in(em, "Emission Strength", glow)
        ring.hide_render = glow <= 0.0
        frames.append(render_to(sc, os.path.join(OUT, "frames", f"button_{name}.png")))
        names.append(name)
    shot("rest", 0.0, 0.0)
    # hover: the cap's satin sheen lifts (a node found by its type: names are localised)
    kp = next(n for n in key.active_material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_in(kp, "Roughness", 0.3)
    shot("hover", 0.0, 0.0)
    set_in(kp, "Roughness", 0.42)
    # the press: down and back over the frames, the bloom swelling then fading
    curve = [(0.35, 0.6), (0.75, 2.4), (1.0, 3.2), (0.85, 2.2), (0.45, 1.0), (0.15, 0.3)]
    for i, (d, g) in enumerate(curve[:BUTTON_PRESS_FRAMES]):
        shot(f"press{i}", d * 0.07, g * 0.45)
    rows, fw, fh = pack_atlas(frames, 1, os.path.join(OUT, "button_atlas.png"))
    to_webp(sc, os.path.join(OUT, "button_atlas.png"))
    edge = (W - KEY_W) / 2 * BUTTON_PX_PER_UNIT + 0.12 * BUTTON_PX_PER_UNIT
    return {
        "atlas": "button_atlas.webp", "frameW": fw, "frameH": fh, "frames": names,
        # 9-slice: the rounded ends keep their size, the middle stretches
        "slice": {"inline": round(edge), "block": round((H - KEY_H) / 2 * BUTTON_PX_PER_UNIT)},
        "key": {"w": round(KEY_W * BUTTON_PX_PER_UNIT), "h": round(KEY_H * BUTTON_PX_PER_UNIT)},
    }

# ----------------------------------------------------------------- the toggle
def render_toggle():
    sc = fresh_scene("FX_Toggle", TOGGLE_PX, TOGGLE_PX)
    studio_lights(sc, 0.5)
    bezel = link(sc, prism("Bezel", rounded_rect(0.62, 0.62, 0.1), -0.02, 0.02))
    bezel.data.materials.append(mat_key_bezel())
    key = link(sc, prism("Key", rounded_rect(0.54, 0.54, 0.08), 0.0, 0.11))
    key.data.materials.append(mat_key())
    bevel(key, 0.03, 4, 25)
    led_mat = mat_emissive("FX_Led", hex_rgba(ACCENT), 0.0)
    led = link(sc, box("Led", 0.3, 0.05, 0.006, y=0.17, z=0.11), key)
    led.data.materials.append(led_mat)
    em = next(n for n in led_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    floor = shadow_catcher(sc)
    # on a light ground the kicker's faint second shadow shows as a box at the
    # frame's edge: the key light alone casts it there (the dark renders are as they were)
    key_shadow_only(sc, not DARK)
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 0.9
    cam = link(sc, bpy.data.objects.new("Cam", cd))
    tilt(cam, 24)
    sc.camera = cam
    frames, names = [], []
    for name, lit, down in (("off", 0.0, 0.0), ("on", 0.9, 0.0), ("offPressed", 0.0, 0.05), ("onPressed", 0.9, 0.05)):
        set_in(em, "Emission Strength", lit)
        set_in(em, "Base Color", hex_rgba(ACCENT) if lit else (0.03, 0.035, 0.03, 1))
        key.location.z = -down
        frames.append(render_to(sc, os.path.join(OUT, "frames", f"toggle_{name}.png")))
        names.append(name)
    rows, fw, fh = pack_atlas(frames, 4, os.path.join(OUT, "toggle_atlas.png"))
    to_webp(sc, os.path.join(OUT, "toggle_atlas.png"))
    return {"atlas": "toggle_atlas.webp", "framePx": TOGGLE_PX, "cols": 4, "rows": rows, "frames": names}

def key_shadow_only(sc, on):
    """While a shadow layer is caught, the key alone casts it (down and right):
    the kicker's own faint shadow falls up and left past the layer's frame,
    and its cut edge showed as a box on a light ground. True: key alone."""
    for o in sc.collection.all_objects:
        if o.type == "LIGHT" and o.name.startswith("Kicker"):
            for owner, prop in ((o.data, "use_shadow"), (getattr(o.data, "cycles", None), "cast_shadow")):
                if owner is not None and hasattr(owner, prop):
                    setattr(owner, prop, not on)

# ----------------------------------------------------------------- the slider
SLIDER_PPU = 200
THUMB_W, THUMB_H, THUMB_T = 0.56, 0.32, 0.12        # along the travel, across, its height

def render_slider():
    """A horizontal slider's thumb: the fader cap's gray satin lacquer on a
    rounded pill, with grip grooves across it. The groove, the lit run and the
    thumb's shadow are the page's; `pill` is the thumb itself inside the frame."""
    sc = fresh_scene("FX_SliderThumb", 1, 1)
    sc["ppu"] = SLIDER_PPU
    studio_lights(sc)
    cap_glints(sc)
    thumb = link(sc, prism("Thumb", rounded_rect(THUMB_W, THUMB_H, THUMB_H * 0.45), 0.0, THUMB_T))
    thumb.data.materials.append(mat_cap_body())
    bevel(thumb, 0.035, 6, 30)
    for i in range(-2, 3):
        groove = link(sc, box("Groove", 0.018, THUMB_H * 0.6, 0.05, x=i * 0.055, z=THUMB_T - 0.014))
        boolean_cut(thumb, groove)
    W, H = THUMB_W + 0.12, THUMB_H + 0.12
    ortho_cam(sc, W, H)
    path = render_to(sc, os.path.join(OUT, "slider_thumb.png"))
    to_webp(sc, path)
    return {"thumb": {
        "file": "slider_thumb.webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y,
        "pill": {"w": round(THUMB_W * SLIDER_PPU, 2), "h": round(THUMB_H * SLIDER_PPU, 2)},
    }}

# ----------------------------------------------------------------- the switch
SWITCH_PPU = 160
SWITCH_W, SWITCH_H = 1.9, 0.86                      # the track: a pill
SWITCH_RIM = 0.05                                   # the rim round its well
SWITCH_KNOB_R = 0.33
SWITCH_MARGIN = 0.03                                # round every layer, in the frame

def mat_switch_well(on):
    """The well the knob slides in: lit in the accent when on; off, a
    charcoal (a light gray in the light variant). Satin, under a thin coat."""
    if on:
        tone = tuple(c * 0.72 for c in hex_rgba(ACCENT)[:3]) + (1,)
    else:
        tone = (0.03, 0.032, 0.034, 1) if DARK else (0.13, 0.135, 0.14, 1)
    return principled("FX_SwitchWell" + ("On" if on else "Off"), tone, rough=0.5, coat=0.25)[0]

def mat_switch_rim():
    tone = (0.02, 0.021, 0.023, 1) if DARK else (0.5, 0.51, 0.52, 1)
    return principled("FX_SwitchRim", tone, metallic=0.4, rough=0.36, coat=0.3)[0]

def mat_switch_knob():
    """The knob: a light gray satin polymer, like the fader cap's but lighter."""
    return principled("FX_SwitchKnob", (0.17, 0.172, 0.178, 1), rough=0.42, coat=0.35)[0]

def render_switch():
    """An on/off switch: the pill track (its rim and its well, on and off) and
    the knob alone, then the knob's shadow alone - the code slides the knob."""
    out = {}
    sc = fresh_scene("FX_Switch", 1, 1)
    sc["ppu"] = SWITCH_PPU
    studio_lights(sc, 0.6)
    rim = link(sc, prism("Rim", rounded_rect(SWITCH_W, SWITCH_H, SWITCH_H / 2 - 0.001), 0.0, 0.06))
    rim.data.materials.append(mat_switch_rim())
    bevel(rim, 0.025, 4, 30)
    iw, ih = SWITCH_W - 2 * SWITCH_RIM, SWITCH_H - 2 * SWITCH_RIM
    well = link(sc, prism("Well", rounded_rect(iw - 0.004, ih - 0.004, ih / 2 - 0.003), 0.0, 0.04))
    bevel(well, 0.012, 3, 30)
    hole = link(sc, prism("WellCut", rounded_rect(iw, ih, ih / 2 - 0.001), 0.035, 0.2))
    boolean_cut(rim, hole)
    W, H = SWITCH_W + 2 * SWITCH_MARGIN, SWITCH_H + 2 * SWITCH_MARGIN
    ortho_cam(sc, W, H)
    track = {}
    for on in (True, False):
        well.data.materials.clear()
        well.data.materials.append(mat_switch_well(on))
        name = "switch_track_on" if on else "switch_track_off"
        path = render_to(sc, os.path.join(OUT, name + ".png"))
        to_webp(sc, path)
        track["on" if on else "off"] = {"file": name + ".webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y}
    out["track"] = track
    for o in (rim, well):
        o.hide_render = True

    # the knob, alone, then its shadow alone (on the well's floor)
    knob = link(sc, prism("Knob", circle(SWITCH_KNOB_R, 128), 0.04, 0.04 + 0.17))
    knob.data.materials.append(mat_switch_knob())
    bevel(knob, 0.075, 8, 30)
    floor = shadow_catcher(sc)
    floor.location.z = 0.04
    floor.hide_render = True
    KW = 2 * SWITCH_KNOB_R + 2 * SWITCH_MARGIN
    sc.camera.data.ortho_scale = KW
    sc.render.resolution_x = sc.render.resolution_y = int(round(KW * SWITCH_PPU))
    path = render_to(sc, os.path.join(OUT, "switch_knob.png"))
    to_webp(sc, path)
    out["knob"] = {"file": "switch_knob.webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y}
    SW = 2 * SWITCH_KNOB_R + 0.6
    sc.camera.data.ortho_scale = SW
    sc.render.resolution_x = sc.render.resolution_y = int(round(SW * SWITCH_PPU))
    knob.visible_camera = False
    floor.hide_render = False
    world_light(sc, 0.0)
    key_shadow_only(sc, True)
    path = render_to(sc, os.path.join(OUT, "switch_knob_shadow.png"))
    key_shadow_only(sc, False)
    world_light(sc, 1.0)
    to_webp(sc, path)
    out["knobShadow"] = {"file": "switch_knob_shadow.webp", "w": sc.render.resolution_x, "h": sc.render.resolution_y}
    # the anchors the code reads, in the track's own pixels: the pill's end
    # (its radius, with the frame's margin) is kept when the track is
    # stretched (9-slice), and the knob's centre sits that far in from either end
    out["endPx"] = round((SWITCH_MARGIN + SWITCH_H / 2) * SWITCH_PPU, 2)
    out["knobPx"] = round(2 * SWITCH_KNOB_R * SWITCH_PPU, 2)
    return out

# ----------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {"variant": VARIANT, "bg": "#" + BG, "accent": "#" + ACCENT}
    want = lambda part: not ONLY or part in ONLY
    if want("fader"):
        meta["fader"] = render_fader()
    if want("knob"):
        meta["knob"] = render_knob()
    if want("button"):
        meta["button"] = render_button()
    if want("toggle"):
        meta["toggle"] = render_toggle()
    if want("slider"):
        meta["slider"] = render_slider()
    if want("switch"):
        meta["switch"] = render_switch()
    path = os.path.join(OUT, "hardware.json")
    if ONLY and os.path.exists(path):
        with open(path) as f:
            old = json.load(f)
        old.update(meta)
        meta = old
    with open(path, "w") as f:
        json.dump(meta, f, indent=2)
    print("FREALLY_FX_DONE", OUT)

main()
