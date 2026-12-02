"""
Freally UI FX - office-copier MIDI <-> audio copy machine  (Blender 4.2 LTS+ incl. 5.x)
======================================================================================

A realistic office copier: paper drawers, an inner output bay with an inclined
tray, a flatbed scanner with a glass platen and a moving lamp carriage, a lid
propped OPEN (white foam pad underneath), a tilted touch panel with START/STOP
keys, a cyan light pipe, vents, seams and micro-textured plastics.
Everything is built in a NEW scene - your open scene is never touched.

TWO MODES
---------
1) UI layers (default) - still images + anchors for the React <CopyMachine>:
     copier_base.png       the machine WITHOUT its lid (transparent background)
     lid_atlas.png         the lid closing, N cropped sprite frames (open -> shut)
     copier_pressed.png    START/STOP/HOME pushed in (UI reveals one via clip-path)
     matte_platen.png      where a sheet on the GLASS can be seen        } alpha masks: holdout
     matte_bay.png         where the COPY in the output bay can be seen  } renders, occlusion baked in
     copier.json           plane quads (image px) for the paper planes, the glass,
                           the lid pad (for the lamp's reflection), the touch
                           screen and the keys

2) Animated video (--animate) - renders the whole story with YOUR clip:
     a sheet printed with your MIDI clip (piano roll) or audio (waveform) is
     shown, flipped over and laid FACE-DOWN on the glass (white side up) -> the
     lamp sweeps fast side to side under the glass (the sheet glows and the ink
     shows through) -> the COPY slides out of the output bay, printed with the
     CONVERTED result:
        MIDI in  -> the copy shows the audio waveform of that MIDI
        audio in -> the copy shows the MIDI notes found in that audio
     Output: copier_story.mp4 (+ the two print PNGs and a .blend you can tweak)

Run (UI layers):
  blender -b --factory-startup --python copier.py -- --out "C:/Users/you/Desktop/renders/copier"
Run (video):
  blender -b --factory-startup --python copier.py -- --animate --source "C:/clips/loop.mid" --out "C:/Users/you/Desktop/renders/copier_video"
  blender -b --factory-startup --python copier.py -- --animate --source "C:/clips/loop.wav" --bpm 140 --out ...
Flags: --result <file>   print THIS on the copy instead of the built-in quick conversion
       --width --height --samples --fps --seconds --accent --glow --gpu --keep-frames
Flipcopy flags:
       --bg <hex>        the ground the machine sits on: the world's lower ramp and a
                         shadow-catcher floor are tinted with it, so reflections agree
                         with the window around the render (FR-010); recorded in copier.json
       --transparent     (--animate) Film Transparent PNG frames in frames/ instead of an
                         MP4, to composite over exactly the ground with ffmpeg
       --icon            (UI mode) also render icon_still.png: the START key and the lid
                         corner, square, on transparent film (the placeholder app icon)
       --vertical        (--animate) reframe the camera for a 9:16 portrait frame
                         (e.g. --width 1080 --height 1920) for short-form video
       --lens <mm>       (--animate) the story camera's starting lens (33; 38 with --vertical)
       --lift <units>    (--vertical) how far the aim is lifted, so the machine sits low (0.5)
       --start-label <png>  (--animate) print the app's START on the START key: a PNG of
                         the word as the app draws it (scripts/promo.mjs), --start-label-em
                         em wide (4); the app draws its word over its layers, a video has no
                         overlay (owner, 2026-10-11: "just like the app")
       --press-start     (--animate) START pressed between the page landing and the lid
                         closing - the producer's press that, in the app, closes the lid
       --still <s>       (--animate) render only the frame at <s> seconds (a quick look)
"""
import bpy, bmesh, math, os, sys, json, struct
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    if "--" + name in ARGS:
        i = ARGS.index("--" + name)
        return True if i + 1 >= len(ARGS) or ARGS[i + 1].startswith("--") else ARGS[i + 1]
    return default

ANIMATE = bool(arg("animate", False))
OUT     = os.path.abspath(arg("out", os.path.join(os.path.expanduser("~"), "Desktop", "freally_renders",
                                                   "copier_video" if ANIMATE else "copier")))
W_PX    = int(arg("width", 1280 if ANIMATE else 1600))
H_PX    = int(arg("height", 720 if ANIMATE else 900))
SAMPLES = int(arg("samples", 48 if ANIMATE else 128))
FPS     = int(arg("fps", 24))
SECONDS = float(arg("seconds", 11))
SOURCE  = arg("source", None)
RESULT  = arg("result", None)
COPIES  = arg("copies", None)          # Flipcopy: "a.mid|MIDI Melody;b.mid|MIDI Chords;..." - a page per layer
GAP     = 1.1                          # Flipcopy: seconds between one copy page and the next leaving the bay
BPM_ARG = float(arg("bpm", 0) or 0)
ACCENT  = str(arg("accent", "79d920"))
GLOW    = str(arg("glow", "22d3ee"))
# the drag frame's lime (FR-022a) - the accent, as the print's own display values
LIME    = tuple(int(ACCENT.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
BG      = arg("bg", None)              # Flipcopy: the ground (FR-010), e.g. "#090c09"
TRANSPARENT = bool(arg("transparent", False))   # Flipcopy: --animate to transparent PNG frames
ICON    = bool(arg("icon", False))     # Flipcopy: UI mode also renders the icon still
VERTICAL = bool(arg("vertical", False))  # Flipcopy: (--animate) a 9:16 reframe for short-form (TASK-100)
# the story camera's lens at its start (it eases 2 mm longer). The portrait cut
# looks from higher and further back (below), where 38 mm fills the narrow
# frame's width with the machine (framed 2026-10-10: 20 mm left it a third)
LENS0   = float(arg("lens", 38.0 if VERTICAL else 33.0))
# Flipcopy: how far the 9:16 cut's aim is lifted (Blender units), so the machine
# sits low in the tall frame (TASK-100, framed 2026-10-10)
LIFT    = float(arg("lift", 0.5))
USE_GPU = bool(arg("gpu", False))
START_LABEL = arg("start-label", None)    # Flipcopy: (--animate) the START key's printed word
START_LABEL_EM = float(arg("start-label-em", 4.0))   # how many em wide that image is
PRESS_START = bool(arg("press-start", False))   # Flipcopy: (--animate) START pressed (the promo)
STILL   = arg("still", None)               # Flipcopy: (--animate) one frame, at this many seconds
LID_FRAMES = int(arg("lid-frames", 10))   # UI mode: lid-closing sprite frames
LID_DEG = float(arg("lid", 72))           # how far the lid is propped open
LID_REST_DEG = 3.0                         # "closed" still leaves a hairline wedge: the lamp leaks out

# ------------------------------------------------------------------ layout (Blender units)
X, Y0, Y1 = 2.2, -1.7, 1.7
Z_DRAWERS, Z_BODY, Z_SCAN, Z_LID = (0.10, 1.20), (1.20, 2.10), (2.10, 2.42), (2.42, 2.70)
BAY = dict(x0=-2.05, x1=1.05, z0=1.30, z1=2.02, back=1.15)
TRAY = dict(x0=-1.95, x1=0.95, y_front=-2.55, y_back=0.95, z_front=1.33, z_back=1.52)
PLATEN = dict(x0=-1.75, x1=1.75, y0=-1.45, y1=0.95)
HINGE_Y = 1.64
SHEET = (2.8, 1.9)                          # paper size (x, depth)
PANEL = dict(x0=1.18, x1=2.15, y_back=-1.70, y_front=-2.25, z_back=2.62, z_front=2.30)
SCREEN_UV = (0.08, 0.66, 0.16, 0.86)
KEYS = {"start": (0.84, 0.36, 0.1), "stop": (0.84, 0.76, 0.05), "home": (0.72, 0.76, 0.042)}
KEY_PUSH = 0.035                           # how far a pressed key goes in (copier_pressed.png, the promo's START)
KEY_TOP = 0.06                             # a key's height above the panel
# the START key's word, the app's size: `fontSize={start.r * 0.55}` (CopyMachine.tsx)
LABEL_EM = 0.55

# ------------------------------------------------------------------ the story's one timeline
# Flipcopy (roadmap owner instruction 22): the story's beats and their times in
# seconds, written ONCE. animate() keys the video from them, copier_sfx.story()
# sounds them, and copier.json "story" hands them to the app, whose phase
# machine plays the same beats in the same order (src/components/copier/story.test.ts).
# ⚠ In the order they happen: the room starts dimming as the lid settles, and
# the copy starts out of the bay while the lamp is still sweeping.
STORY_BEATS = ("flip", "land", "lidStart", "lidHit", "lidBounce", "lidSettle",
               "dim", "beep", "sweepStart", "ejectStart", "sweepEnd", "undim", "ejectEnd")

def story_times(pages=1):
    t0, passes, per = 4.7, 6, 0.40
    t_end = t0 + passes * per
    lid_settle = 4.3
    times = {
        "flip": 2.2, "land": 3.1,
        "lidStart": 3.3, "lidHit": 3.95, "lidBounce": 4.1, "lidSettle": lid_settle,
        "beep": lid_settle + 0.12,
        "dim": t0 - 0.4, "sweepStart": t0, "sweepEnd": t_end, "undim": t_end + 0.1,
        # the first page; each later one leaves GAP seconds after the one before
        "ejectStart": t0 + 0.9, "ejectEnd": t_end + 1.4,
    }
    # the beats' order IS their time order - the app plays them in this order
    assert [times[b] for b in STORY_BEATS] == sorted(times[b] for b in STORY_BEATS), "STORY_BEATS out of time order"
    times = {b: round(times[b], 4) for b in STORY_BEATS}
    return dict(times=times, passes=passes, per=per, gap=GAP, pages=pages,
                seconds=round(11.0 + (pages - 1) * GAP, 3))

def hex_norm(h):
    return "#" + h.lstrip("#").lower()

# ------------------------------------------------------------------ generic helpers
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

def set_in(node, names, value, required=True):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return node.inputs[n]
    if required:
        raise KeyError(names)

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
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def material(name, color, rough=0.45, metal=0.0, coat=0.0, sss=0.0, transmission=0.0,
             emit=None, emit_strength=0.0, micro=0.0, spec=0.5):
    m, nt, out = new_material(name)
    N = nt.nodes.new
    p = N("ShaderNodeBsdfPrincipled")
    set_in(p, "Base Color", hex_rgba(color) if isinstance(color, str) else color)
    set_in(p, "Metallic", metal)
    set_in(p, ["Specular IOR Level", "Specular"], spec)
    if coat:
        set_in(p, ["Coat Weight", "Clearcoat"], coat)
    if sss:
        set_in(p, ["Subsurface Weight", "Subsurface"], sss)
        set_in(p, ["Subsurface Scale"], 0.05, required=False)
    if transmission:
        set_in(p, ["Transmission Weight", "Transmission"], transmission)
        set_in(p, "IOR", 1.5)
    if emit:
        set_in(p, ["Emission Color", "Emission"], hex_rgba(emit))
        set_in(p, "Emission Strength", emit_strength)
    tc = N("ShaderNodeTexCoord")
    rn = N("ShaderNodeTexNoise"); set_in(rn, "Scale", 7.0); set_in(rn, "Detail", 3.0)
    nt.links.new(tc.outputs["Object"], sock(rn, "Vector"))
    rr = N("ShaderNodeMapRange")
    set_in(rr, "To Min", max(0.02, rough - 0.05)); set_in(rr, "To Max", min(1.0, rough + 0.05))
    nt.links.new(rn.outputs["Fac"], sock(rr, "Value")); nt.links.new(rr.outputs["Result"], sock(p, "Roughness"))
    if micro:
        mn = N("ShaderNodeTexNoise"); set_in(mn, "Scale", 900.0); set_in(mn, "Detail", 2.0)
        nt.links.new(tc.outputs["Object"], sock(mn, "Vector"))
        bump = N("ShaderNodeBump"); set_in(bump, "Strength", micro); set_in(bump, "Distance", 0.0015)
        nt.links.new(mn.outputs["Fac"], sock(bump, "Height")); nt.links.new(bump.outputs["Normal"], sock(p, "Normal"))
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    return m

def paper_material(name, image_path=None, color="fbfbf9", printed_side="front"):
    """Paper with a printed side and a plain WHITE side.

    Both sides are diffuse paper mixed with a little diffuse TRANSLUCENCY whose
    colour is the print - so when the copier lamp passes UNDER a face-down
    sheet, the white back glows and the ink shows through, mirrored, exactly
    like holding a printout up to a light."""
    m, nt, out = new_material(name)
    N = nt.nodes.new
    geo = N("ShaderNodeNewGeometry")
    white = hex_rgba(color)
    front = N("ShaderNodeBsdfPrincipled"); set_in(front, "Roughness", 0.85)
    set_in(front, ["Specular IOR Level", "Specular"], 0.25)
    back = N("ShaderNodeBsdfPrincipled"); set_in(back, "Roughness", 0.9)
    set_in(back, ["Specular IOR Level", "Specular"], 0.2); set_in(back, "Base Color", white)
    tr = N("ShaderNodeBsdfTranslucent")
    if image_path:
        tex = N("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image_path, check_existing=False)
        tex.interpolation = "Cubic"
        nt.links.new(tex.outputs["Color"], sock(front, "Base Color"))
        nt.links.new(tex.outputs["Color"], sock(tr, "Color"))
    else:
        set_in(front, "Base Color", white); set_in(tr, "Color", white)
    mix_f = N("ShaderNodeMixShader"); mix_f.inputs[0].default_value = 0.22
    nt.links.new(front.outputs[0], mix_f.inputs[1]); nt.links.new(tr.outputs[0], mix_f.inputs[2])
    mix_b = N("ShaderNodeMixShader"); mix_b.inputs[0].default_value = 0.35
    nt.links.new(back.outputs[0], mix_b.inputs[1]); nt.links.new(tr.outputs[0], mix_b.inputs[2])
    side = N("ShaderNodeMixShader")                      # Backfacing: 0 = front, 1 = back
    nt.links.new(geo.outputs["Backfacing"], side.inputs[0])
    if printed_side == "front":
        nt.links.new(mix_f.outputs[0], side.inputs[1]); nt.links.new(mix_b.outputs[0], side.inputs[2])
    else:
        nt.links.new(mix_b.outputs[0], side.inputs[1]); nt.links.new(mix_f.outputs[0], side.inputs[2])
    nt.links.new(side.outputs[0], out.inputs["Surface"])
    return m

def emission_material(name, color, strength):
    m, nt, out = new_material(name)
    em = nt.nodes.new("ShaderNodeEmission")
    set_in(em, "Color", hex_rgba(color)); set_in(em, "Strength", strength)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m, em

def start_label(sc, key_ob, r, image_path):
    """Flipcopy (owner, 2026-10-11: *"i want the start button to be just like the
    app"*): the word START printed on the START key, as the app prints it -
    CopyMachine.tsx's `copier__start-label`, the display font at 800 in the ink
    `--color-on-primary`, `r * LABEL_EM` high, turned to the panel. The app draws
    it over its rendered layers - flat to the screen, turned by `panelTilt` - and a
    video has no overlay, so here it is a decal a child of the key (a press takes
    it in with the key), which `face_the_camera` turns to the screen as the app's
    word is. The image is the app's own word, drawn by Chromium
    (`scripts/lib/start-label.mjs`): START_LABEL_EM em wide, as tall as its
    aspect says."""
    img = bpy.data.images.load(os.path.abspath(image_path), check_existing=False)
    w = START_LABEL_EM * LABEL_EM * r
    h = w * img.size[1] / img.size[0]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new((x * w / 2, y * h / 2, 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for loop, st in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = st
    m, nt, out = new_material("FX_StartLabel")
    N = nt.nodes.new
    tex = N("ShaderNodeTexImage")
    tex.image, tex.interpolation, tex.extension = img, "Cubic", "CLIP"
    ink = N("ShaderNodeBsdfPrincipled")                  # the image's colour IS the app's ink
    nt.links.new(tex.outputs["Color"], sock(ink, "Base Color"))
    set_in(ink, "Roughness", 0.4)
    clear = N("ShaderNodeBsdfTransparent")
    mix = N("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(ink.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "blend_method"):
        m.blend_method = "HASHED"
    # a hair above the key's top, so the two never fight for the same depth
    ob = obj_from_bm(sc, "StartLabel", bm, m, parent=key_ob, loc=(0.0, 0.0, KEY_TOP + 0.0012))
    ob.visible_shadow = False
    return ob

def face_the_camera(B, frame):
    """Flipcopy: the START word flat to the screen, as the app's overlay is: facing
    the camera at `frame` (the press), its baseline along the panel's own
    across-edge as the screen shows it (the app's `panelTilt`: the touch screen's
    top edge), and a hair in front of the key along the line of sight - so the
    camera sees it exactly on the key, unsquashed by the panel's slope, which a
    word lying in the key's face would be."""
    sc, cam, ob = B["sc"], B["cam"], B["start_label"]
    k, c, r = B["keys"]["start"]
    sc.frame_set(frame)
    top = k.matrix_world @ Vector((0.0, 0.0, KEY_TOP))
    view = (cam.matrix_world.translation - top).normalized()       # towards the camera
    across = (B["face"](1, 0) - B["face"](0, 0)).normalized()
    across = (across - view * across.dot(view)).normalized()
    up = view.cross(across)
    ob.matrix_world = Matrix.Translation(top + view * (0.6 * r)) @ Matrix((across, up, view)).transposed().to_4x4()

def fresh_scene(name):
    old = bpy.data.scenes.get(name)
    if old:
        for o in list(old.collection.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for c in list(old.collection.children):
            bpy.data.collections.remove(c)
        bpy.data.scenes.remove(old)
    sc = bpy.data.scenes.new(name)
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = W_PX, H_PX
    r.film_transparent = not ANIMATE or TRANSPARENT
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.cycles.samples = SAMPLES
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    for vt in ("Khronos PBR Neutral", "AgX", "Standard"):
        try:
            sc.view_settings.view_transform = vt
            break
        except TypeError:
            continue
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
    return sc

def obj_from_bm(sc, name, bm, mat=None, parent=None, loc=None, sharp_deg=None):
    for f in bm.faces:
        f.smooth = True
    if sharp_deg is not None:
        bm.normal_update()
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp_deg):
                e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    if loc:
        ob.location = loc
    if mat:
        ob.data.materials.append(mat)
    return ob

def bevel(ob, width, seg=5, angle=30):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments, m.limit_method = width, seg, "ANGLE"
    m.angle_limit = math.radians(angle)
    try:
        m.harden_normals = True
    except Exception:
        pass

def cube_bm(cx, cy, cz, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    return bm

def box(sc, name, c, s, mat, bev=0.0, seg=5, parent=None):
    ob = obj_from_bm(sc, name, cube_bm(*c, *s), mat, parent)
    if bev:
        bevel(ob, bev, seg)
    return ob

def prism(pts, axis, a0, a1):
    def v3(p, a):
        return {"x": (a, p[0], p[1]), "y": (p[0], a, p[1]), "z": (p[0], p[1], a)}[axis]
    bm = bmesh.new()
    lo = [bm.verts.new(v3(p, a0)) for p in pts]
    hi = [bm.verts.new(v3(p, a1)) for p in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def circle_pts(r, n=64):
    return [(r * math.cos(i / n * 2 * math.pi), r * math.sin(i / n * 2 * math.pi)) for i in range(n)]

def cutter(sc, name, c, s):
    return obj_from_bm(sc, name, cube_bm(*c, *s))

def boolean(sc, ob, name, cutters):
    coll = bpy.data.collections.new(name)
    sc.collection.children.link(coll)
    for c in cutters:
        for col in list(c.users_collection):
            col.objects.unlink(c)
        coll.objects.link(c)
        c.hide_render = True
        c.display_type = "WIRE"
    m = ob.modifiers.new("Cuts", "BOOLEAN")
    m.operation, m.operand_type, m.collection = "DIFFERENCE", "COLLECTION", coll
    try:
        m.solver = "EXACT"
    except Exception:
        pass

def sheet_mesh(sc, name, mat):
    """A sheet of paper lying in its own XY plane, centred, with 0..1 UVs."""
    w, d = SHEET
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new((-w / 2, -d / 2, 0)), bm.verts.new((w / 2, -d / 2, 0)),
          bm.verts.new((w / 2, d / 2, 0)), bm.verts.new((-w / 2, d / 2, 0))]
    f = bm.faces.new(vs)
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    return obj_from_bm(sc, name, bm, mat)

def area_light(sc, name, loc, target, size, watts, color=(1, 1, 1), glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size, ld.energy, ld.color = size, watts, color
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_glossy = glossy
    sc.collection.objects.link(ob)
    return ob

def studio_world(sc):
    w = bpy.data.worlds.new("FX_CopierWorld")
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # Flipcopy: with --bg, the world below the horizon IS the ground, so the glass,
    # the glossy panel and the keys reflect the colour the window paints around them
    low = hex_rgba(BG) if BG else (0.006, 0.006, 0.008, 1)
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = low
    ramp.color_ramp.elements[1].position = 0.9; ramp.color_ramp.elements[1].color = (0.07, 0.075, 0.085, 1)
    mr = nt.nodes.new("ShaderNodeMapRange"); set_in(mr, "From Min", -1.0); set_in(mr, "From Max", 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], sock(mr, "Value"))
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], sock(bg, "Color"))
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sc.world = w

def render_to(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)

# ------------------------------------------------------------------ plane frames for the paper paths
def bay_frame(s, x=0.0, lift=0.006):
    """Point on the output tray. s = 0 at the exit (back) .. 1 at the front edge."""
    t = TRAY
    y = t["y_back"] + (t["y_front"] - t["y_back"]) * s
    z = t["z_back"] + (t["z_front"] - t["z_back"]) * s
    return Vector((x, y, z + lift))

TRAY_TILT = math.atan2(TRAY["z_back"] - TRAY["z_front"], TRAY["y_back"] - TRAY["y_front"])   # rises toward the back
PLATEN_Z = Z_SCAN[1] + 0.003
SHEET_ON_GLASS = Vector(((PLATEN["x0"] + PLATEN["x1"]) / 2, (PLATEN["y0"] + PLATEN["y1"]) / 2, PLATEN_Z))

# ------------------------------------------------------------------ build the machine
def build():
    sc = fresh_scene("FX_CopyMachine")
    studio_world(sc)
    M = dict(
        shell=material("FX_CopierShell", "e2e5e9", rough=0.42, coat=0.12, micro=0.05),
        lower=material("FX_CopierLower", "40454e", rough=0.5, micro=0.07),
        seam=material("FX_Seam", "121418", rough=0.6),
        tray=material("FX_TrayPlastic", "cfd3d9", rough=0.5, micro=0.04),
        bay=material("FX_BayDark", "2b2f36", rough=0.6, micro=0.04),
        glass=material("FX_Platen", "d9e6e3", rough=0.02, transmission=1.0, coat=0.4),
        pad=material("FX_LidPad", "eef0ec", rough=0.9, sss=0.05, micro=0.12),
        inside=material("FX_ScannerInside", "1a1d22", rough=0.7),
        panel=material("FX_PanelBody", "30343c", rough=0.45, micro=0.04),
        screen=material("FX_TouchGlass", (0.004, 0.005, 0.007, 1), rough=0.05, coat=1.0, spec=0.6),
        start=material("FX_StartKey", ACCENT, rough=0.3, coat=0.7, sss=0.5, emit=ACCENT, emit_strength=0.5),
        stop=material("FX_StopKey", "e5484d", rough=0.3, coat=0.7, sss=0.4, emit="e5484d", emit_strength=0.25),
        key=material("FX_SoftKey", "d9dde3", rough=0.55, sss=0.1),
        pipe=material("FX_LightPipe", "d8fbff", rough=0.45, transmission=0.9, emit=GLOW, emit_strength=3.0),
        slot=material("FX_SlotDark", (0.002, 0.002, 0.003, 1), rough=0.9, spec=0.0),
        metal=material("FX_Hinge", "9aa0a8", rough=0.35, metal=1.0),
        rubber=material("FX_Rubber", "16181c", rough=0.85),
    )
    parts = {}

    # drawers (seams + handle recesses are real boolean cuts)
    zc0, zc1 = Z_DRAWERS
    lower = box(sc, "Cabinet", (0, 0, (zc0 + zc1) / 2), (2 * X, Y1 - Y0, zc1 - zc0), M["lower"])
    cuts = []
    for i, (d0, d1) in enumerate(((0.16, 0.63), (0.68, 1.15))):
        for z in (d0, d1):
            cuts.append(cutter(sc, f"SeamH{i}{z}", (0, Y0, z), (2 * X - 0.28, 0.05, 0.014)))
        for xs in (-X + 0.14, X - 0.14):
            cuts.append(cutter(sc, f"SeamV{i}{xs}", (xs, Y0, (d0 + d1) / 2), (0.014, 0.05, d1 - d0)))
        cuts.append(cutter(sc, f"Handle{i}", (-0.2, Y0, d1 - 0.12), (1.3, 0.14, 0.07)))
    boolean(sc, lower, "FX_CutCabinet", cuts)
    bevel(lower, 0.06, 5)
    for i, (d0, d1) in enumerate(((0.16, 0.63), (0.68, 1.15))):
        box(sc, f"HandleBack{i}", (-0.2, Y0 + 0.065, d1 - 0.12), (1.3, 0.01, 0.07), M["seam"])
        box(sc, f"LevelWindow{i}", (1.55, Y0 - 0.004, (d0 + d1) / 2), (0.36, 0.01, 0.12), M["glass"], bev=0.01)

    # body with the inner output bay
    zb0, zb1 = Z_BODY
    body = box(sc, "Body", (0, 0, (zb0 + zb1) / 2), (2 * X, Y1 - Y0, zb1 - zb0), M["shell"])
    b = BAY
    bay_cut = cutter(sc, "CutBay", ((b["x0"] + b["x1"]) / 2, (Y0 + b["back"]) / 2 - 0.1, (b["z0"] + b["z1"]) / 2),
                     (b["x1"] - b["x0"], b["back"] - Y0 + 0.2, b["z1"] - b["z0"]))
    vents = [cutter(sc, f"Vent{i}", (X, -0.9 + i * 0.22, (zb0 + zb1) / 2), (0.1, 0.08, 0.5)) for i in range(8)]
    boolean(sc, body, "FX_CutBody", [bay_cut] + vents)
    bevel(body, 0.06, 5)
    box(sc, "BayBack", ((b["x0"] + b["x1"]) / 2, b["back"] - 0.01, (b["z0"] + b["z1"]) / 2),
        (b["x1"] - b["x0"], 0.02, b["z1"] - b["z0"]), M["bay"])
    box(sc, "ExitSlit", ((TRAY["x0"] + TRAY["x1"]) / 2, b["back"] - 0.025, TRAY["z_back"] + 0.06),
        (TRAY["x1"] - TRAY["x0"] + 0.1, 0.01, 0.045), M["slot"])
    t = TRAY
    tray_pts = [(t["y_front"], t["z_front"]), (t["y_back"], t["z_back"]),
                (t["y_back"], t["z_back"] - 0.05), (t["y_front"], t["z_front"] - 0.05)]
    tray = obj_from_bm(sc, "OutTray", prism(tray_pts, "x", t["x0"] - 0.05, t["x1"] + 0.05), M["tray"])
    bevel(tray, 0.015, 3)
    parts["bay"] = [tray]

    # scanner: platen glass over a real cavity, scan carriage parked at home
    zs0, zs1 = Z_SCAN
    scanner = box(sc, "Scanner", (0, 0, (zs0 + zs1) / 2), (2 * X, Y1 - Y0, zs1 - zs0), M["shell"])
    p = PLATEN
    boolean(sc, scanner, "FX_CutScanner", [cutter(sc, "CutPlaten", ((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2, zs1),
                                                  (p["x1"] - p["x0"], p["y1"] - p["y0"], 0.24))])
    bevel(scanner, 0.05, 5)
    box(sc, "ScannerFloor", ((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2, zs1 - 0.115),
        (p["x1"] - p["x0"], p["y1"] - p["y0"], 0.01), M["inside"])
    glass = box(sc, "PlatenGlass", ((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2, zs1 - 0.006),
                (p["x1"] - p["x0"], p["y1"] - p["y0"], 0.012), M["glass"])
    carriage = box(sc, "ScanCarriage", (0, (p["y0"] + p["y1"]) / 2, zs1 - 0.07),
                   (0.12, p["y1"] - p["y0"] - 0.06, 0.07), M["seam"], bev=0.01)
    lamp_mat, lamp_em = emission_material("FX_ScanLamp", "e8fbff", 0.0)
    lamp = box(sc, "ScanLamp", (0, (p["y0"] + p["y1"]) / 2, zs1 - 0.03), (0.03, p["y1"] - p["y0"] - 0.1, 0.012), lamp_mat)
    lamp.parent = carriage
    lamp.location = (0, 0, 0)
    lamp.data.transform(__import__("mathutils").Matrix.Translation((0, -(p["y0"] + p["y1"]) / 2, -(zs1 - 0.07))))
    carriage.data.transform(__import__("mathutils").Matrix.Translation((0, -(p["y0"] + p["y1"]) / 2, -(zs1 - 0.07))))
    carriage.location = (p["x0"] + 0.1, (p["y0"] + p["y1"]) / 2, zs1 - 0.07)
    box(sc, "PipeFront", (0, Y0 - 0.012, zs0 + 0.02), (2 * X - 0.2, 0.02, 0.025), M["pipe"], bev=0.008)

    # flatbed lid, hinged at the back and propped OPEN; white foam pad underneath
    zl0, zl1 = Z_LID
    hinge = bpy.data.objects.new("LidHinge", None)
    sc.collection.objects.link(hinge)
    hinge.location = (0, HINGE_Y, zl0)
    depth = HINGE_Y - Y0 - 0.02
    lid = box(sc, "Lid", (0, -depth / 2, (zl1 - zl0) / 2), (2 * X - 0.04, depth, zl1 - zl0), M["shell"], bev=0.05, parent=hinge)
    pad = box(sc, "LidPad", ((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2 - HINGE_Y, -0.004),
              (p["x1"] - p["x0"] + 0.25, p["y1"] - p["y0"] + 0.25, 0.012), M["pad"], parent=hinge)
    hinge.rotation_euler = (-math.radians(LID_DEG), 0, 0)
    for hx in (-1.4, 1.4):
        box(sc, "Hinge", (hx, HINGE_Y + 0.02, zl0 + 0.02), (0.42, 0.16, 0.14), M["metal"], bev=0.02)
    parts["top"] = [lid, pad]

    # tilted touch panel on the front-right
    P = PANEL
    wedge = [(P["y_back"], P["z_back"] - 0.3), (P["y_back"], P["z_back"]), (P["y_front"], P["z_front"]),
             (P["y_front"], P["z_front"] - 0.12)]
    panel = obj_from_bm(sc, "Panel", prism(wedge, "x", P["x0"], P["x1"]), M["panel"])
    bevel(panel, 0.04, 5)
    face_o = Vector((P["x0"], P["y_front"], P["z_front"]))
    face_u = Vector((P["x1"] - P["x0"], 0, 0))
    face_v = Vector((0, P["y_back"] - P["y_front"], P["z_back"] - P["z_front"]))
    normal = face_u.cross(face_v).normalized()
    if normal.z < 0:
        normal = -normal
    def face(u, v, lift=0.0):
        return face_o + face_u * u + face_v * v + normal * lift
    su0, su1, sv0, sv1 = SCREEN_UV
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in (face(su0, sv1, 0.004), face(su1, sv1, 0.004), face(su1, sv0, 0.004), face(su0, sv0, 0.004))]
    bm.faces.new(vs)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.01)
    screen_mat, screen_em = emission_material("FX_ScreenGlow", GLOW, 0.0)
    scr = obj_from_bm(sc, "TouchScreen", bm, M["screen"])
    keys = {}
    label = None
    for name, (ku, kv, r) in KEYS.items():
        c = face(ku, kv)
        k = obj_from_bm(sc, "Key_" + name, prism(circle_pts(r, 64), "z", 0.0, KEY_TOP),
                        M["start"] if name == "start" else M["stop"] if name == "stop" else M["key"], loc=c, sharp_deg=35)
        k.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
        bevel(k, r * 0.25, 4, 35)
        keys[name] = (k, c, r)
        if name == "start" and START_LABEL and ANIMATE:
            label = start_label(sc, k, r, START_LABEL)

    area_light(sc, "Key", (-6.5, -9.0, 11.0), (0, 0, 2.0), 6.0, 2600)
    area_light(sc, "Fill", (9.0, -6.0, 5.5), (0, 0, 2.0), 7.0, 800, (0.86, 0.91, 1.0))
    area_light(sc, "Rim", (1.0, 8.5, 9.0), (0, 0, 2.5), 5.0, 2200, (0.9, 0.93, 1.0))
    area_light(sc, "Top", (0, -2.0, 13.0), (0, 0, 2.0), 9.0, 650, glossy=False)

    # Flipcopy: with --bg, a shadow-catcher floor under the machine. On transparent
    # film it leaves only the contact shadow, as alpha over the ground the window
    # paints; its tint is the ground, so the light it bounces is the room's colour.
    # ⚠ Far larger than the frame: the catcher darkens every point the machine
    # hides some sky from, so a floor whose edge is in view draws that edge.
    if BG:
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ((-60.0, -60.0, 0.0), (60.0, -60.0, 0.0), (60.0, 60.0, 0.0), (-60.0, 60.0, 0.0))]
        bm.faces.new(vs)
        floor = obj_from_bm(sc, "GroundCatcher", bm, material("FX_Ground", BG, rough=0.8, spec=0.2))
        floor.is_shadow_catcher = True
        # ⚠ A CONTACT shadow, not the studio's long ones: the big Key, Fill and
        # Rim lights are light-linked away from the floor (they still light the
        # machine), so only the soft Top light and the sky leave a shadow on it.
        # Caught, their long soft shadows reached every edge of the frame.
        skip = bpy.data.collections.new("FX_NotTheFloor")
        skip.objects.link(floor)
        skip.collection_objects[0].light_linking.link_state = "EXCLUDE"      # the floor, its only object
        for name in ("Key", "Fill", "Rim"):
            sc.objects[name].light_linking.receiver_collection = skip

    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    # "just the top": glass + lid + touch panel + the output tray the copy slides onto.
    # The plugin UI and the video use the same framing, so they look identical.
    cd.lens = 33
    cam.location = (4.0, -9.9, 9.4)
    cam.rotation_euler = (Vector((-0.35, 0.3, 2.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    for vl in sc.view_layers:
        vl.update()
    return dict(sc=sc, cam=cam, keys=keys, start_label=label, face=face, normal=normal, carriage=carriage, lamp_em=lamp_em,
                glass=glass, screen=scr, screen_em=screen_em, parts=parts, hinge=hinge, pad=pad)

# ------------------------------------------------------------------ anchors + UI layers
def to_px(sc, cam, co):
    v = world_to_camera_view(sc, cam, Vector(co))
    return [round(v.x * W_PX, 2), round((1.0 - v.y) * H_PX, 2)]

def proxy(sc, name, corners):
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in corners]
    bm.faces.new(vs)
    mat, _ = emission_material("FX_MatteWhite", "ffffff", 1.0)
    return obj_from_bm(sc, name, bm, mat)

def plane_quads():
    """World-space corners (TL, TR, BR, BL as seen from the front) of the paper planes."""
    w, d = SHEET
    c = SHEET_ON_GLASS
    platen = [Vector((c.x - w / 2, c.y + d / 2, c.z)), Vector((c.x + w / 2, c.y + d / 2, c.z)),
              Vector((c.x + w / 2, c.y - d / 2, c.z)), Vector((c.x - w / 2, c.y - d / 2, c.z))]
    xm = (TRAY["x0"] + TRAY["x1"]) / 2
    bay = [bay_frame(0.0, xm - w / 2), bay_frame(0.0, xm + w / 2), bay_frame(1.0, xm + w / 2), bay_frame(1.0, xm - w / 2)]
    return dict(platen=platen, bay=bay)

def lid_objects(B):
    return [o for o in B["sc"].collection.all_objects if o.type == "MESH" and o.parent is B["hinge"]]

def lid_angle(t):
    """0 = propped open, 1 = shut (resting on the hairline wedge). Ease-in: lids fall."""
    e = t * t
    return -math.radians(LID_DEG + (LID_REST_DEG - LID_DEG) * e)

def crop_box(B, frames):
    """Pixel box that holds the lid in every sprite frame (so all frames share one crop)."""
    sc, cam, hinge = B["sc"], B["cam"], B["hinge"]
    xs, ys = [], []
    for i in range(frames):
        hinge.rotation_euler = (lid_angle(i / max(1, frames - 1)), 0, 0)
        for vl in sc.view_layers:
            vl.update()
        for o in lid_objects(B):
            for c in o.bound_box:
                x, y = to_px(sc, cam, o.matrix_world @ Vector(c))
                xs.append(x); ys.append(y)
    pad = 8
    x0, x1 = max(0, int(min(xs)) - pad), min(W_PX, int(max(xs)) + pad)
    y0, y1 = max(0, int(min(ys)) - pad), min(H_PX, int(max(ys)) + pad)
    return x0, y0, x1, y1

def render_ui_layers(B):
    sc, cam, hinge = B["sc"], B["cam"], B["hinge"]
    lid = lid_objects(B)
    meshes = [o for o in sc.collection.all_objects if o.type == "MESH" and not o.hide_render]
    body = [o for o in meshes if o not in lid]

    # 1) the machine WITHOUT its lid (the lid is a sprite drawn on top)
    for o in lid:
        o.visible_camera = False
    render_to(sc, os.path.join(OUT, "copier_base.png"))
    for k, c, r in B["keys"].values():
        k.location = c - B["normal"] * KEY_PUSH
    render_to(sc, os.path.join(OUT, "copier_pressed.png"))
    for k, c, r in B["keys"].values():
        k.location = c

    # 2) holdout mattes (lid excluded - the lid sprite is drawn above the paper anyway)
    quads = plane_quads()
    old = sc.cycles.use_denoising
    sc.cycles.use_denoising = False
    for name, corners in quads.items():
        pr = proxy(sc, "Matte_" + name, corners)
        for o in body:
            o.is_holdout = True
        render_to(sc, os.path.join(OUT, f"matte_{name}.png"))
        for o in body:
            o.is_holdout = False
        bpy.data.objects.remove(pr, do_unlink=True)
    sc.cycles.use_denoising = old
    for o in lid:
        o.visible_camera = True

    # 3) the lid closing, as N cropped sprite frames packed into one atlas
    x0, y0, x1, y1 = crop_box(B, LID_FRAMES)
    for o in body:
        o.visible_camera = False
    r = sc.render
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x = x0 / W_PX, x1 / W_PX
    r.border_min_y, r.border_max_y = 1 - y1 / H_PX, 1 - y0 / H_PX
    frames = []
    for i in range(LID_FRAMES):
        hinge.rotation_euler = (lid_angle(i / max(1, LID_FRAMES - 1)), 0, 0)
        path = os.path.join(OUT, "lid", f"lid_{i:02d}.png")
        render_to(sc, path)
        frames.append(path)
    r.use_border = r.use_crop_to_border = False
    hinge.rotation_euler = (lid_angle(0.0), 0, 0)
    for o in body:
        o.visible_camera = True
    cols = 4
    rows = pack_atlas(frames, cols, os.path.join(OUT, "lid_atlas.png"))

    # 4) anchors
    face, p = B["face"], PLATEN
    su0, su1, sv0, sv1 = SCREEN_UV
    for vl in sc.view_layers:
        vl.update()
    Mh = hinge.matrix_world
    pad = lambda x, y: Mh @ Vector((x, y - HINGE_Y, -0.012))
    zs1 = Z_SCAN[1]
    a = {
        "imagePx": [W_PX, H_PX],
        "sheetUnits": list(SHEET),
        "planes": {k: [to_px(sc, cam, c) for c in v] for k, v in quads.items()},
        "planeUnits": {"platen": list(SHEET),
                       "bay": [SHEET[0], math.hypot(TRAY["y_back"] - TRAY["y_front"], TRAY["z_back"] - TRAY["z_front"])]},
        "glass": [to_px(sc, cam, (x, y, zs1)) for x, y in ((p["x0"], p["y1"]), (p["x1"], p["y1"]), (p["x1"], p["y0"]), (p["x0"], p["y0"]))],
        "lidPadOpen": [to_px(sc, cam, pad(x, y)) for x, y in ((p["x0"], p["y0"]), (p["x1"], p["y0"]), (p["x1"], p["y1"]), (p["x0"], p["y1"]))],
        "seam": [to_px(sc, cam, (p["x0"], Y0 + 0.02, zs1 + 0.03)), to_px(sc, cam, (p["x1"], Y0 + 0.02, zs1 + 0.03))],
        "screen": [to_px(sc, cam, face(u, v, 0.016)) for u, v in ((su0, sv1), (su1, sv1), (su1, sv0), (su0, sv0))],
        "lid": {"atlas": "lid_atlas.png", "frames": LID_FRAMES, "cols": cols, "rows": rows,
                "crop": [x0, y0, x1, y1], "order": "open->shut"},
        "keys": {},
        "mattes": {k: f"matte_{k}.png" for k in quads},
        "base": "copier_base.png", "pressed": "copier_pressed.png",
        # Flipcopy: what this render was made with (FR-010: the ground gate compares
        # "bg" and "accent" with the tokens) and the story's one timeline
        "accent": hex_norm(ACCENT), "glow": hex_norm(GLOW),
        "story": dict(beats=list(STORY_BEATS), **story_times()),
    }
    if BG:
        a["bg"] = hex_norm(BG)
    n = B["normal"]
    side = n.cross(Vector((0, 0, 1))).normalized()
    for name, (k, c, rr) in B["keys"].items():
        cc = to_px(sc, cam, c + n * 0.06)
        e = to_px(sc, cam, c + n * 0.06 + side * rr)
        a["keys"][name] = {"c": cc, "r": round(math.dist(cc, e), 2)}
    with open(os.path.join(OUT, "copier.json"), "w") as f:
        json.dump(a, f, indent=1)
    if ICON:
        render_icon_still(B)

def render_icon_still(B):
    """Flipcopy: the placeholder app icon's source - the green START key and the
    corner of the lid above it, square, on transparent film. Rendered from the
    same scene as every UI layer, so the icon is the machine's own key."""
    sc, cam, hinge = B["sc"], B["cam"], B["hinge"]
    k, c, r = B["keys"]["start"]
    old = (cam.location.copy(), cam.rotation_euler.copy(), cam.data.lens, sc.render.resolution_x,
           sc.render.resolution_y, hinge.rotation_euler.copy())
    n = B["normal"]
    hinge.rotation_euler = (lid_angle(1.0), 0, 0)          # the lid shut, its corner above the panel
    cam.location = c + n * 0.95 + Vector((0.12, -0.12, 0.42))
    cam.rotation_euler = (c + Vector((-0.14, 0.12, 0.06)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    sc.render.resolution_x = sc.render.resolution_y = 1024
    render_to(sc, os.path.join(OUT, "icon_still.png"))
    cam.location, cam.rotation_euler, cam.data.lens, sc.render.resolution_x, sc.render.resolution_y, hinge.rotation_euler = old

def pack_atlas(paths, cols, out_path):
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
        rr, cc = divmod(k, cols)
        atlas[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w] = f
    img = bpy.data.images.new("atlas", cols * w, rows * h, alpha=True)
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(np.ascontiguousarray(atlas[::-1]).ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return rows

# ================================================================== PRINTS FROM REAL FILES
# (numpy ships inside Blender; nothing else is needed)
import numpy as np

FONT5x7 = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    " ": ".....|.....|.....|.....|.....|.....|.....", "-": ".....|.....|.....|#####|.....|.....|.....",
    ">": "#....|.#...|..#..|...#.|..#..|.#...|#....", ":": ".....|..#..|..#..|.....|..#..|..#..|.....",
    ".": ".....|.....|.....|.....|.....|.##..|.##..", "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.", "(": "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ")": ".#...|..#..|...#.|...#.|...#.|..#..|.#...", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "_": ".....|.....|.....|.....|.....|.....|#####",
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def note_name(p):
    return f"{NOTE_NAMES[p % 12]}{p // 12 - 1}"

def read_midi(path):
    """Minimal Standard MIDI File reader.
    -> dict(notes=[(start_beat, len_beats, pitch, vel, channel)], bpm, ppq, tracks, timesig, names)"""
    data = open(path, "rb").read()
    if data[:4] != b"MThd":
        raise ValueError("not a MIDI file")
    # A damaged or crafted file ends in a ValueError, never an IndexError, a
    # zero division or a runaway number (Gemini's review, S-3).
    try:
        return _parse_midi(data)
    except (IndexError, struct.error) as e:
        raise ValueError("the MIDI file is cut short or damaged") from e

def _parse_midi(data):
    fmt, ntrk, div = struct.unpack(">HHH", data[8:14])
    # Ticks per beat. Zero divided by zero; the top bit means SMPTE time
    # (frames per second), which this reader does not count in.
    if div == 0 or div & 0x8000:
        raise ValueError("the MIDI file's time division is not ticks per beat")
    pos, notes, bpm, timesig, names = 14, [], None, (4, 4), []
    def vlq(p):
        v = 0
        for _ in range(4):  # a MIDI number is at most four bytes
            b = data[p]; p += 1
            v = (v << 7) | (b & 0x7F)
            if b < 0x80:
                return v, p
        raise ValueError("the MIDI file holds a number longer than four bytes")
    for _ in range(ntrk):
        while data[pos:pos + 4] != b"MTrk":
            pos += 8 + struct.unpack(">I", data[pos + 4:pos + 8])[0]
        ln = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        p, end, tick, status, active = pos + 8, pos + 8 + ln, 0, 0, {}
        if end > len(data):
            raise ValueError("a MIDI track runs past the end of the file")
        while p < end:
            delta, p = vlq(p)
            tick += delta
            if data[p] & 0x80:
                status = data[p]; p += 1
            if status == 0xFF:
                kind = data[p]; p += 1
                l, p = vlq(p)
                body = data[p:p + l]
                # A zero tempo, a zero numerator, or a denominator past a
                # 64th note means nothing: the default stands.
                if kind == 0x51 and bpm is None and int.from_bytes(body, "big") > 0:
                    bpm = 60_000_000 / int.from_bytes(body, "big")
                elif kind == 0x58 and len(body) >= 2 and body[0] > 0 and body[1] <= 6:
                    timesig = (body[0], 2 ** body[1])
                elif kind == 0x03 and body:
                    names.append(body.decode("latin-1", "replace").strip())
                p += l
            elif status in (0xF0, 0xF7):
                l, p = vlq(p)
                p += l
            else:
                kind, ch = status & 0xF0, status & 0x0F
                a1 = data[p]; p += 1
                a2 = 0
                if kind not in (0xC0, 0xD0):
                    a2 = data[p]; p += 1
                if kind == 0x90 and a2 > 0:
                    active[(ch, a1)] = (tick, a2)
                elif kind == 0x80 or (kind == 0x90 and a2 == 0):
                    if (ch, a1) in active:
                        t0, vel = active.pop((ch, a1))
                        notes.append((t0 / div, max(1, tick - t0) / div, a1, vel, ch))
        pos = end
    if not notes:
        raise ValueError("the MIDI file has no notes")
    return dict(notes=sorted(notes), bpm=bpm or 120.0, ppq=div, tracks=ntrk, timesig=timesig, names=names)

def read_audio(path):
    """-> (mono float32 samples, sample_rate, info). Uses Blender's audio engine
    (anything FFmpeg reads: wav/aiff/flac/mp3/ogg) when present, else a WAV reader."""
    try:
        import aud
        snd = aud.Sound(path)
        rate, ch = int(snd.specs[0]), int(snd.specs[1])
        a = np.asarray(snd.data(), dtype=np.float32)
        return (a.mean(axis=1) if a.ndim == 2 else a), rate, dict(channels=ch, bits=None)
    except Exception:
        pass
    data = open(path, "rb").read()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("use a .wav here (or run inside the full Blender app, which reads mp3/flac/ogg too)")
    pos, fmt = 12, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            # A cut format chunk, or one with no channels or no rate, is a
            # ValueError rather than a struct error or a zero division
            # (Gemini's review, S-3).
            try:
                tag, ch, rate, _, _, bits = struct.unpack("<HHIIHH", body[:16])
                if tag == 0xFFFE:
                    tag = struct.unpack("<H", body[24:26])[0]
            except struct.error as e:
                raise ValueError("the WAV's format chunk is cut short") from e
            if ch == 0 or rate == 0:
                raise ValueError("the WAV names no channels or no sample rate")
            fmt = (tag, ch, rate, bits)
        elif cid == b"data" and fmt:
            tag, ch, rate, bits = fmt
            if tag == 3 and bits == 32:
                a = np.frombuffer(body, "<f4")
            elif tag == 1 and bits == 16:
                a = np.frombuffer(body, "<i2") / 32768.0
            elif tag == 1 and bits == 24:
                b = np.frombuffer(body[:len(body) // 3 * 3], np.uint8).reshape(-1, 3)
                a = ((b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16)) << 8 >> 8) / 8388608.0
            elif tag == 1 and bits == 32:
                a = np.frombuffer(body, "<i4") / 2147483648.0
            else:
                raise ValueError(f"unsupported WAV encoding tag={tag} bits={bits}")
            a = a[: len(a) // ch * ch].reshape(-1, ch).mean(axis=1).astype(np.float32)
            return a, rate, dict(channels=ch, bits=bits)
        pos += 8 + size + (size & 1)
    raise ValueError("no audio data in the WAV")

# The longest MIDI clip synth_midi renders: half an hour, far past any clip
# a copier shows, and about 160 MB of samples at 22,050 Hz.
MAX_SYNTH_SEC = 30 * 60

def synth_midi(notes, bpm, rate=22050):
    """Quick additive render so a MIDI clip has a waveform to print (the real
    plugin renders through YOUR synth instead - see the .md)."""
    spb = 60.0 / bpm
    end = max(n[0] + n[1] for n in notes) * spb + 0.6
    # The buffer is sized from the clip's last note, so one note far out (a
    # crafted delta time) asked for terabytes (Gemini's review, S-3).
    if end > MAX_SYNTH_SEC:
        raise ValueError(f"the MIDI clip runs {end / 60:.0f} minutes - longer than this machine renders")
    out = np.zeros(int(end * rate) + 1, np.float32)
    for s, l, pitch, vel, *_ in notes:
        f = 440.0 * 2 ** ((pitch - 69) / 12)
        n0, n = int(s * spb * rate), int((l * spb + 0.35) * rate)
        t = np.arange(n) / rate
        env = np.minimum(1.0, t / 0.005) * np.exp(-t / 0.45)
        env[int(l * spb * rate):] *= np.exp(-np.arange(n - int(l * spb * rate)) / (0.08 * rate))
        tone = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)
        seg = out[n0:n0 + n]
        seg += (vel / 127.0) * env[:len(seg)] * tone[:len(seg)]
    return out / max(1e-6, np.abs(out).max()) * 0.9, rate

def transcribe(audio, rate, bpm):
    """Rough monophonic audio -> notes so the video has something honest to print.
    (Your plugin uses its real extractor instead - MIDI Master: extract::split.)"""
    target = 11025
    idx = np.arange(0, len(audio) * target / rate) * rate / target
    x = np.interp(idx, np.arange(len(audio)), audio).astype(np.float32)
    hop, win = 128, 512
    frames = max(1, (len(x) - win) // hop)
    env = np.array([np.sqrt(np.mean(x[i * hop:i * hop + win] ** 2) + 1e-12) for i in range(frames)])
    db = 20 * np.log10(env + 1e-9)
    rise = np.maximum(0, np.r_[0, db[2:] - db[:-2], 0])          # 2-frame rise catches soft attacks
    onsets, last = [], -99
    floor = db.max() - 40
    for i in range(1, frames - 1):
        if rise[i] > 2.0 and rise[i] >= rise[i - 1] and rise[i] >= rise[i + 1] and db[i + 1] > floor and i - last > 6:
            onsets.append(i); last = i
    if db[1] > floor and (not onsets or onsets[0] > 6):
        onsets.insert(0, 0)                                          # a clip that starts on a note
    if not onsets:
        onsets = [0]
    hp = np.r_[x[:1], x[1:] - 0.97 * x[:-1]]                         # tilt away from the bass
    notes, spb, size = [], 60.0 / bpm, 2048
    for k, i in enumerate(onsets):
        j = onsets[k + 1] if k + 1 < len(onsets) else frames
        a0 = min(len(hp) - size, i * hop + win)
        if a0 < 0:
            continue
        seg = hp[a0:a0 + size] * np.hanning(size)
        acf = np.fft.irfft(np.abs(np.fft.rfft(seg, 2 * size)) ** 2)[:size]
        lo, hi = int(target / 1200), int(target / 60)
        if acf[0] <= 0:
            continue
        lag = lo + int(np.argmax(acf[lo:hi]))
        if acf[lag] / acf[0] < 0.25:
            continue
        pitch = int(round(69 + 12 * math.log2(target / lag / 440.0)))
        q = lambda sec: round(sec / spb * 4) / 4                      # 16th-note grid
        s0, s1 = q(i * hop / target), q(j * hop / target)
        notes.append((s0, max(0.25, min(2.0, s1 - s0)), max(24, min(96, pitch)), 100, 0))
    return notes or [(0.0, 1.0, 60, 100, 0)]

def estimate_bpm(audio, rate):
    return 120.0

class Canvas:
    """RGBA float image, top-down rows, with the few drawing ops a print needs."""
    def __init__(self, w, h, seed=7):
        rng = np.random.default_rng(seed)
        self.w, self.h, self.rng = w, h, rng
        paper = 0.978 + rng.normal(0, 0.004, (h, w, 1)).astype(np.float32)     # bright white copy paper
        self.px = np.concatenate([np.clip(paper, 0, 1) * np.array([1.0, 1.0, 0.996], np.float32), np.ones((h, w, 1), np.float32)], axis=2)
        self.ink = np.zeros((h, w), np.float32)
        self.lime = np.zeros((h, w), np.float32)   # Flipcopy: the drag frame and DRAG TO DAW
    def rect(self, x0, y0, x1, y1, a=1.0):
        x0, x1 = int(max(0, min(self.w, x0))), int(max(0, min(self.w, x1)))
        y0, y1 = int(max(0, min(self.h, y0))), int(max(0, min(self.h, y1)))
        if x1 > x0 and y1 > y0:
            np.maximum(self.ink[y0:y1, x0:x1], a, out=self.ink[y0:y1, x0:x1])
    def text(self, s, x, y, dot=4, gap=1, a=1.0):
        cx = x
        for ch in s.upper():
            rows = FONT5x7.get(ch, FONT5x7[" "]).split("|")
            for r, row in enumerate(rows):
                for c, bit in enumerate(row):
                    if bit == "#":
                        self.rect(cx + c * (dot + gap), y + r * (dot + gap), cx + c * (dot + gap) + dot, y + r * (dot + gap) + dot, a)
            cx += 6 * (dot + gap)
        return cx
    def lime_rect(self, x0, y0, x1, y1, a=1.0):
        x0, x1 = int(max(0, min(self.w, x0))), int(max(0, min(self.w, x1)))
        y0, y1 = int(max(0, min(self.h, y0))), int(max(0, min(self.h, y1)))
        if x1 > x0 and y1 > y0:
            np.maximum(self.lime[y0:y1, x0:x1], a, out=self.lime[y0:y1, x0:x1])
    def lime_text(self, s, x, y, dot=4, gap=1):
        cx = x
        for ch in s.upper():
            rows = FONT5x7.get(ch, FONT5x7[" "]).split("|")
            for r, row in enumerate(rows):
                for c, bit in enumerate(row):
                    if bit == "#":
                        self.lime_rect(cx + c * (dot + gap), y + r * (dot + gap), cx + c * (dot + gap) + dot, y + r * (dot + gap) + dot)
            cx += 6 * (dot + gap)
        return cx
    def lime_frame(self, x0, y0, x1, y1, t=6):
        self.lime_rect(x0, y0, x1, y0 + t); self.lime_rect(x0, y1 - t, x1, y1)
        self.lime_rect(x0, y0, x0 + t, y1); self.lime_rect(x1 - t, y0, x1, y1)
    def finish(self, toner=(0.07, 0.07, 0.08)):
        ink = self.ink
        k = np.pad(ink, 1, mode="edge")           # soften edges like fused toner
        ink = (k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:] + 4 * ink) / 8.0
        ink *= 0.92 + self.rng.normal(0, 0.05, ink.shape).astype(np.float32)
        speck = self.rng.random(ink.shape) < 0.00035
        ink = np.clip(np.maximum(ink, speck * 0.55), 0, 1)
        col = self.px[..., :3] * (1 - ink[..., None]) + np.array(toner, np.float32) * ink[..., None]
        if self.lime.any():                        # Flipcopy: the lime drag frame, over the toner
            lime = self.lime[..., None]
            col = col * (1 - lime) + np.array(LIME, np.float32) * lime
        self.px[..., :3] = col
        return self.px

def header(cv, title, sub):
    cv.text(title, 60, 42, dot=6, gap=2)
    cv.text(sub, 60, 112, dot=3, gap=1, a=0.75)
    cv.rect(60, 150, cv.w - 60, 154, 0.8)

def footer(cv, lines):
    """The clip's DATA, printed like a receipt: one row per line, two columns."""
    step = 36
    y = cv.h - 40 - step * ((len(lines) + 1) // 2)
    cv.rect(60, y - 16, cv.w - 60, y - 14, 0.6)
    for i, line in enumerate(lines):
        cv.text(line, 60 + (i % 2) * (cv.w // 2 - 20), y + (i // 2) * step, dot=3, gap=1, a=0.85)

def dbfs(x):
    return 20 * math.log10(max(1e-9, x))

def draw_piano_roll(notes, bpm, title, sub, data_lines, w=2048, h=1390, drag=False):
    cv = Canvas(w, h, seed=11)
    header(cv, title, sub)
    x0, x1, y0 = 110, w - 60, 200
    y1 = h - (440 if drag else 330)                # room for the velocity lane + data (+ DRAG TO DAW)
    vy0, vy1 = y1 + 30, y1 + 130                   # velocity lane
    beats = max(4.0, math.ceil(max(n[0] + n[1] for n in notes) / 4) * 4)
    lo = min(n[2] for n in notes) - 2
    hi = max(n[2] for n in notes) + 2
    rows = hi - lo + 1
    rh = (y1 - y0) / rows
    for b in range(int(beats) + 1):
        x = x0 + (x1 - x0) * b / beats
        bar = b % 4 == 0
        cv.rect(x - (1.5 if bar else 0.6), y0, x + (1.5 if bar else 0.6), y1, 0.55 if bar else 0.18)
        cv.rect(x - 0.6, vy0, x + 0.6, vy1, 0.15)
        if bar and b < beats:
            cv.text(str(b // 4 + 1), x + 8, y0 - 34, dot=3, gap=1, a=0.8)
    for pnum in range(lo, hi + 1):
        y = y1 - (pnum - lo + 1) * rh
        if pnum % 12 == 0:
            cv.rect(x0, y + rh - 1, x1, y + rh, 0.35)
            cv.text(note_name(pnum), 30, y + rh / 2 - 10, dot=2, gap=1, a=0.7)
        if pnum % 12 in (1, 3, 6, 8, 10):
            cv.rect(x0, y, x1, y + rh, 0.05)
    for s_, l, pnum, vel, *_ in notes:
        xa = x0 + (x1 - x0) * s_ / beats
        xb = x0 + (x1 - x0) * (s_ + l) / beats
        y = y1 - (pnum - lo + 1) * rh
        cv.rect(xa + 1, y + 1.5, xb - 1, y + rh - 1.5, 0.35 + 0.65 * vel / 127)
        vh = (vy1 - vy0) * vel / 127                 # velocity stalk + head, like a DAW's lane
        cv.rect(xa, vy1 - vh, xa + 3, vy1, 0.9)
        cv.rect(xa - 3, vy1 - vh - 3, xa + 6, vy1 - vh + 3, 0.9)
    cv.rect(x0, y1, x1, y1 + 2, 0.9)
    cv.rect(x0, vy1, x1, vy1 + 2, 0.7)
    cv.text("VEL", 30, vy0 + 40, dot=2, gap=1, a=0.7)
    if drag:
        # Flipcopy (FR-022a; owner, 2026-09-26): the lime frame round the clip is
        # the drag handle, and DRAG TO DAW runs across the bottom, below the clip.
        cv.lime_frame(x0 - 22, y0 - 42, x1 + 22, vy1 + 20)
        label, dot, gap = "DRAG TO DAW", 5, 2
        cv.lime_text(label, (w - len(label) * 6 * (dot + gap)) / 2, vy1 + 42, dot=dot, gap=gap)
    footer(cv, data_lines)
    return cv.finish()

def draw_waveform(audio, rate, title, sub, data_lines, w=2048, h=1390, bpm=None):
    cv = Canvas(w, h, seed=13)
    header(cv, title, sub)
    x0, x1, y0 = 70, w - 60, 210
    y1 = h - 400                                   # waveform
    sy0, sy1 = y1 + 40, y1 + 190                   # spectrogram strip
    cols = x1 - x0
    n = len(audio)
    edges = np.linspace(0, n, cols + 1).astype(int)
    starts = np.minimum(edges[:-1], n - 1)
    mx = np.maximum.reduceat(audio, starts)
    mn = np.minimum.reduceat(audio, starts)
    sq = np.add.reduceat(audio.astype(np.float64) ** 2, starts)
    rms = np.sqrt(sq / np.maximum(1, np.diff(edges)))
    peak = max(1e-6, float(np.abs(audio).max()))
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2 * 0.92
    cv.rect(x0, mid - 0.6, x1, mid + 0.6, 0.4)
    for c in range(cols):
        cv.rect(x0 + c, mid - mx[c] / peak * half, x0 + c + 1, mid - mn[c] / peak * half + 1, 0.55)
        r = rms[c] / peak * half
        cv.rect(x0 + c, mid - r, x0 + c + 1, mid + r + 1, 0.95)
    # spectrogram: 48 log-spaced bands, darker = louder
    win = 2048
    hop = max(256, n // 512)
    frames = max(1, (n - win) // hop)
    bands = 48
    freqs = np.fft.rfftfreq(win, 1 / rate)
    edges_hz = np.geomspace(40, min(16000, rate / 2 - 1), bands + 1)
    bidx = np.clip(np.searchsorted(freqs, edges_hz), 1, len(freqs) - 1)
    spec = np.zeros((bands, frames), np.float32)
    hann = np.hanning(win).astype(np.float32)
    for i in range(frames):
        mag = np.abs(np.fft.rfft(audio[i * hop:i * hop + win] * hann))
        for b in range(bands):
            spec[b, i] = mag[bidx[b]:max(bidx[b] + 1, bidx[b + 1])].mean()
    spec = 20 * np.log10(spec + 1e-6)
    spec = np.clip((spec - (spec.max() - 60)) / 60, 0, 1)
    bh = (sy1 - sy0) / bands
    for i in range(frames):
        xa = x0 + cols * i / frames
        xb = x0 + cols * (i + 1) / frames
        for b in range(bands):
            if spec[b, i] > 0.05:
                y = sy1 - (b + 1) * bh
                cv.rect(xa, y, xb + 0.5, y + bh + 0.5, float(spec[b, i]) * 0.9)
    cv.text("HZ", 30, sy0 + 60, dot=2, gap=1, a=0.7)
    if bpm:
        bars = (n / rate) / (4 * 60.0 / bpm)
        for bar in range(int(bars) + 1):
            x = x0 + cols * bar / bars
            cv.rect(x - 0.6, y0, x + 0.6, sy1, 0.2)
            cv.text(str(bar + 1), x + 8, y0 - 34, dot=3, gap=1, a=0.8)
    footer(cv, data_lines)
    return cv.finish()

def midi_data_lines(m, notes, bpm):
    ts = m.get("timesig", (4, 4)) if m else (4, 4)
    beats = max(n[0] + n[1] for n in notes)
    lo, hi = min(n[2] for n in notes), max(n[2] for n in notes)
    vels = [n[3] for n in notes]
    lines = [f"TEMPO {bpm:.1f} BPM", f"TIME SIG {ts[0]}/{ts[1]}",
             f"LENGTH {beats / ts[0]:.2f} BARS", f"NOTES {len(notes)}",
             f"RANGE {note_name(lo)} - {note_name(hi)}", f"VELOCITY {min(vels)} - {max(vels)}"]
    if m:
        lines += [f"PPQ {m['ppq']}", f"TRACKS {m['tracks']}"]
    return lines

def audio_data_lines(audio, rate, info, bpm, label="SOURCE"):
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    lines = [f"SAMPLE RATE {rate} HZ", f"LENGTH {len(audio) / rate:.2f} S",
             f"PEAK {dbfs(float(np.abs(audio).max())):.1f} DBFS", f"RMS {dbfs(rms):.1f} DBFS"]
    if info and info.get("channels"):
        lines.append(f"CHANNELS {info['channels']}")
    if info and info.get("bits"):
        lines.append(f"BIT DEPTH {info['bits']}")
    if bpm:
        lines.append(f"TEMPO {bpm:.1f} BPM")
    return lines

def save_rgba(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path

def make_prints(out_dir):
    """Reads --source (and optional --result) and writes original.png + copy.png,
    each printed with the clip itself AND its data."""
    os.makedirs(out_dir, exist_ok=True)
    src = SOURCE
    m = None
    if not src:   # built-in demo clip so the script always runs
        notes = [(i * 0.5, 0.5, p, 100, 0) for i, p in enumerate([60, 63, 67, 70, 72, 70, 67, 63, 58, 62, 65, 70, 74, 70, 65, 62])]
        src_kind, bpm, name = "midi", BPM_ARG or 120.0, "DEMO CLIP"
    else:
        name = os.path.splitext(os.path.basename(src))[0][:28]
        src_kind = "midi" if src.lower().endswith((".mid", ".midi")) else "audio"
        if src_kind == "midi":
            m = read_midi(src)
            notes, bpm = m["notes"], BPM_ARG or m["bpm"]
        else:
            audio, rate, info = read_audio(src)
            bpm = BPM_ARG or estimate_bpm(audio, rate)
    if src_kind == "midi":
        original = draw_piano_roll(notes, bpm, "ORIGINAL - MIDI", f"{name}", midi_data_lines(m, notes, bpm))
        if RESULT:
            audio, rate, info = read_audio(RESULT)
            how = "RENDERED"
        else:
            audio, rate = synth_midi(notes, bpm)
            info, how = dict(channels=1, bits=None), "QUICK RENDER"
        copy = draw_waveform(audio, rate, "COPY - AUDIO", f"{name}  {how}", audio_data_lines(audio, rate, info, bpm), bpm=bpm)
    else:
        original = draw_waveform(audio, rate, "ORIGINAL - AUDIO", f"{name}", audio_data_lines(audio, rate, info, bpm), bpm=bpm)
        if COPIES:
            # Flipcopy: one page per layer, each drawn from the .mid it is (Print = file)
            entries = [e.split("|", 1) for e in COPIES.split(";") if e.strip()]
            pages = []
            for i, (path, title) in enumerate(entries):
                mi = read_midi(path)
                pages.append(draw_piano_roll(mi["notes"], bpm, title, f"{name}  PAGE {i + 1}/{len(entries)}",
                                             midi_data_lines(mi, mi["notes"], bpm), drag=True))
            return (save_rgba(original, os.path.join(out_dir, "original.png")),
                    [save_rgba(pg, os.path.join(out_dir, f"copy_{i + 1}.png")) for i, pg in enumerate(pages)], src_kind)
        if RESULT:
            m2 = read_midi(RESULT)
            notes, how = m2["notes"], "EXTRACTED"
        else:
            m2, notes, how = None, transcribe(audio, rate, bpm), "QUICK TRANSCRIBE"
        copy = draw_piano_roll(notes, bpm, "COPY - MIDI", f"{name}  {how}", midi_data_lines(m2, notes, bpm))
    return (save_rgba(original, os.path.join(out_dir, "original.png")),
            [save_rgba(copy, os.path.join(out_dir, "copy.png"))], src_kind)

# ------------------------------------------------------------------ the story (animation)
def key(ob, frame, **props):
    for k, v in props.items():
        setattr(ob, k, v)
        ob.keyframe_insert(k, frame=frame)

def animate(B):
    sc = B["sc"]
    sc.render.use_persistent_data = True          # keep the BVH between frames: big win for animations
    cy = sc.cycles
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 8, 3, 3
    cy.transmission_bounces, cy.transparent_max_bounces = 6, 8
    orig_png, copy_pngs, kind = make_prints(os.path.join(OUT, "prints"))
    # Flipcopy: the story's one timeline (GAP more seconds per extra page, unless --seconds says otherwise)
    S = story_times(len(copy_pngs))
    T = S["times"]
    seconds = SECONDS if "--seconds" in ARGS else S["seconds"]
    fps, total = FPS, int(seconds * FPS)
    sc.frame_start, sc.frame_end = 1, total
    sc.render.fps = fps
    F = lambda sec: max(1, int(round(sec * fps)))

    sheet = sheet_mesh(sc, "Original", paper_material("FX_PaperOriginal", orig_png))
    copies = [sheet_mesh(sc, f"Copy{i + 1}", paper_material(f"FX_PaperCopy{i + 1}", pth))
              for i, pth in enumerate(copy_pngs)]

    # 1) the original is shown printed-side UP, flipped over (long edge), and laid
    #    FACE-DOWN on the glass - so what the camera sees on the glass is WHITE paper
    g = SHEET_ON_GLASS + Vector((0, 0, 0.002))
    key(sheet, 1, location=g + Vector((0.25, -0.55, 1.55)), rotation_euler=(0.35, 0.05, 0.10))
    key(sheet, F(1.3), location=g + Vector((0.20, -0.45, 1.45)), rotation_euler=(0.30, 0.04, 0.08))
    key(sheet, F(T["flip"]), location=g + Vector((0.08, -0.15, 0.70)), rotation_euler=(math.pi * 0.62, 0.02, 0.03))
    key(sheet, F(T["land"] - 0.2), location=g + Vector((0.0, 0.0, 0.05)), rotation_euler=(math.pi, 0.0, 0.0))
    key(sheet, F(T["land"]), location=g, rotation_euler=(math.pi, 0.0, 0.0))

    # 1b) the lid swings shut over it (fast, then a soft landing with a tiny bounce)
    hinge = B["hinge"]
    open_r, shut_r = -math.radians(LID_DEG), -math.radians(LID_REST_DEG)
    key(hinge, 1, rotation_euler=(open_r, 0, 0))
    key(hinge, F(T["lidStart"]), rotation_euler=(open_r, 0, 0))
    key(hinge, F(T["lidHit"]), rotation_euler=(shut_r - math.radians(0.8), 0, 0))
    key(hinge, F(T["lidBounce"]), rotation_euler=(shut_r - math.radians(2.2), 0, 0))
    key(hinge, F(T["lidSettle"]), rotation_euler=(shut_r, 0, 0))

    # 1c) Flipcopy (owner, 2026-10-11, the promo): START pressed - the producer's
    #     press, once the page has landed and before the lid swings, which is
    #     what closes the lid in the app. Not a story beat (the app's key is the
    #     producer's to press): copier.json's timeline is untouched.
    if PRESS_START:
        k, c, r = B["keys"]["start"]
        down = c - B["normal"] * KEY_PUSH
        key(k, F(T["land"]), location=c)
        key(k, F(T["land"] + 0.07), location=down)
        key(k, F(T["lidStart"] + 0.1), location=down)
        key(k, F(T["lidStart"] + 0.2), location=c)

    # 2) the scan lamp: FAST, linear, side to side under the glass
    prefs = bpy.context.preferences.edit
    old_interp = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    car = B["carriage"]
    yz = (car.location.y, car.location.z)
    x_home, x_a, x_b = PLATEN["x0"] + 0.1, PLATEN["x0"] + 0.12, PLATEN["x1"] - 0.12
    passes, t0, per = S["passes"], T["sweepStart"], S["per"]
    key(car, 1, location=(x_home, *yz))
    key(car, F(t0 - 0.15), location=(x_a, *yz))
    for i in range(passes):
        key(car, F(t0 + (i + 1) * per), location=((x_b if i % 2 == 0 else x_a), *yz))
    t_end = t0 + passes * per
    key(car, F(t_end + 0.5), location=(x_home, *yz))
    lamp = B["lamp_em"].inputs["Strength"]
    for f, v in ((1, 0.0), (F(t0 - 0.3), 0.0), (F(t0 - 0.1), 160.0), (F(t0 + 0.1), 70.0),
                 (F(t_end - 0.1), 70.0), (F(t_end + 0.15), 0.0)):
        lamp.default_value = v
        lamp.keyframe_insert("default_value", frame=f)

    # the leak: the shut lid rests on a hairline wedge, so the lamp spills out of
    # the front seam as it sweeps. Three parts ride the carriage along that seam:
    #   a hot emissive strip in the gap, a point light just outside it (lights the
    #   lid and scanner faces), and a soft camera-facing glow card (fake bloom).
    cy, cz = car.location.y, car.location.z
    leak_mat, leak_em = emission_material("FX_Leak", "9ff3ff", 0.0)
    leak = box(sc, "LightLeak", (0, 0, 0), (0.34, 0.01, 0.05), leak_mat)
    leak.parent = car
    leak.location = (0, Y0 + 0.004 - cy, Z_SCAN[1] + 0.035 - cz)
    pl = bpy.data.lights.new("LeakGlow", "POINT")
    pl.shadow_soft_size, pl.color = 0.2, hex_rgba("a6f2ff")[:3]
    plo = bpy.data.objects.new("LeakGlow", pl)
    sc.collection.objects.link(plo)
    plo.parent = car
    plo.location = (0, Y0 - 0.22 - cy, Z_SCAN[1] + 0.05 - cz)
    m, nt, out = new_material("FX_LeakBloom")
    N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    sx = N("ShaderNodeMath"); sx.operation = "DIVIDE"; sx.inputs[1].default_value = 0.8
    sz = N("ShaderNodeMath"); sz.operation = "DIVIDE"; sz.inputs[1].default_value = 0.34
    nt.links.new(sep.outputs["X"], sx.inputs[0]); nt.links.new(sep.outputs["Z"], sz.inputs[0])
    comb = N("ShaderNodeCombineXYZ")
    nt.links.new(sx.outputs[0], comb.inputs["X"]); nt.links.new(sz.outputs[0], comb.inputs["Y"])
    ln = N("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(comb.outputs[0], ln.inputs[0])
    fall = N("ShaderNodeMapRange"); fall.clamp = True
    set_in(fall, "From Min", 0.0); set_in(fall, "From Max", 1.0); set_in(fall, "To Min", 1.0); set_in(fall, "To Max", 0.0)
    nt.links.new(ln.outputs["Value"], sock(fall, "Value"))
    sq = N("ShaderNodeMath"); sq.operation = "POWER"; sq.inputs[1].default_value = 2.2
    nt.links.new(fall.outputs["Result"], sq.inputs[0])
    em = N("ShaderNodeEmission"); set_in(em, "Color", hex_rgba("7fe9ff")); set_in(em, "Strength", 0.0)
    tr = N("ShaderNodeBsdfTransparent")
    mix = N("ShaderNodeMixShader")
    nt.links.new(sq.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    bm = bmesh.new()
    for v in ((-0.85, 0, -0.36), (0.85, 0, -0.36), (0.85, 0, 0.36), (-0.85, 0, 0.36)):
        bm.verts.new(v)
    bm.faces.new(bm.verts[:])
    card = obj_from_bm(sc, "LeakBloom", bm, m)
    card.parent = car
    card.location = (0, Y0 - 0.03 - cy, Z_SCAN[1] + 0.04 - cz)
    card.visible_shadow = False
    prefs.keyframe_new_interpolation_type = "LINEAR"
    # the whole seam glows faintly while the lamp is on (light escapes all along the lid edge)
    seam_mat, seam_em = emission_material("FX_SeamGlow", "8feeff", 0.0)
    seam = box(sc, "SeamGlow", (0, Y0 + 0.003, Z_SCAN[1] + 0.03), (2 * X - 0.3, 0.004, 0.035), seam_mat)
    seam.visible_shadow = False
    for f, v in ((1, 0.0), (F(t0 - 0.3), 0.0), (F(t0 - 0.1), 14.0), (F(t0 + 0.1), 6.0), (F(t_end - 0.1), 6.0), (F(t_end + 0.15), 0.0)):
        seam_em.inputs["Strength"].default_value = v
        seam_em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    for f, v, e, b in ((1, 0.0, 0.0, 0.0), (F(t0 - 0.3), 0.0, 0.0, 0.0), (F(t0 - 0.1), 4200.0, 260.0, 26.0), (F(t0 + 0.1), 2000.0, 160.0, 15.0),
                       (F(t_end - 0.1), 2000.0, 160.0, 15.0), (F(t_end + 0.15), 0.0, 0.0, 0.0)):
        pl.energy = v
        pl.keyframe_insert("energy", frame=f)
        leak_em.inputs["Strength"].default_value = e
        leak_em.inputs["Strength"].keyframe_insert("default_value", frame=f)
        em.inputs["Strength"].default_value = b
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)

    ld = bpy.data.lights.new("ScanLight", "AREA")
    ld.shape, ld.size, ld.size_y = "RECTANGLE", 0.06, PLATEN["y1"] - PLATEN["y0"]
    ld.color = hex_rgba("e8fbff")[:3]
    sl = bpy.data.objects.new("ScanLight", ld)
    sc.collection.objects.link(sl)
    sl.parent = car
    sl.location = (0, 0, 0.04)                           # just under the glass, shining up
    for f, v in ((1, 0.0), (F(t0 - 0.3), 0.0), (F(t0 - 0.1), 2600.0), (F(t0 + 0.1), 1300.0),
                 (F(t_end - 0.1), 1300.0), (F(t_end + 0.15), 0.0)):
        ld.energy = v
        ld.keyframe_insert("energy", frame=f)
    prefs.keyframe_new_interpolation_type = old_interp

    # the studio dims a little while the lamp runs, so the leaking light reads
    for lname in ("Key", "Fill", "Rim", "Top"):
        lo = sc.objects.get(lname)
        if not lo:
            continue
        base = lo.data.energy
        for f, k in ((1, 1.0), (F(T["dim"]), 1.0), (F(t0 - 0.1), 0.38), (F(T["undim"]), 0.38), (F(T["undim"] + 0.5), 1.0)):
            lo.data.energy = base * k
            lo.data.keyframe_insert("energy", frame=f)
        lo.data.energy = base

    # touch screen wakes up while copying
    st = B["screen"]
    st.data.materials.clear()
    scr_mat, scr_em = emission_material("FX_ScreenLive", GLOW, 0.4)
    st.data.materials.append(scr_mat)
    for f, v in ((1, 0.4), (F(t0 - 0.4), 0.4), (F(t0 - 0.1), 3.0), (F(t_end + 2.0), 3.0), (F(t_end + 2.6), 0.8)):
        scr_em.inputs["Strength"].default_value = v
        scr_em.inputs["Strength"].keyframe_insert("default_value", frame=f)

    # 3) the COPY comes out of the output bay - printed side up, the converted clip
    xc = (TRAY["x0"] + TRAY["x1"]) / 2
    rest_s = 1.0 - (SHEET[1] / 2 + 0.05) / (TRAY["y_back"] - TRAY["y_front"])   # front edge near the tray lip
    start_s = -(SHEET[1] / 2 + 0.03) / (TRAY["y_back"] - TRAY["y_front"])        # front edge at the exit slit
    ejects = []
    for i, copy in enumerate(copies):
        # Flipcopy: page i leaves GAP s after the one before, rides a hair higher
        # (so it slides over the pages already out), and rests fanned onto them.
        lag, lift = i * S["gap"], 0.006 + 0.0045 * i
        start = bay_frame(start_s, xc, lift=lift)
        # each rests a step back along the tray (in s, so it follows the tilt) and
        # to the right, so the pages under it show as a stack: their front strips,
        # each with its own DRAG TO DAW, step out from under the one on top
        end = bay_frame(rest_s - 0.014 * i, xc, lift=lift) + Vector((0.07 * i, 0, 0))
        spin = 0.0 if i == 0 else math.radians(0.5) * (1 if i % 2 else -1)
        copy.hide_render = True
        copy.keyframe_insert("hide_render", frame=1)
        copy.hide_render = False
        copy.keyframe_insert("hide_render", frame=F(T["ejectStart"] - 0.05 + lag))
        key(copy, 1, location=start, rotation_euler=(TRAY_TILT, 0, 0))
        key(copy, F(T["ejectStart"] + lag), location=start, rotation_euler=(TRAY_TILT, 0, 0))
        key(copy, F(T["ejectEnd"] - 0.3 + lag), location=end + Vector((0, -0.06, -0.003)), rotation_euler=(TRAY_TILT, 0, spin))
        key(copy, F(T["ejectEnd"] + lag), location=end, rotation_euler=(TRAY_TILT, 0, spin))
        ejects.append((T["ejectStart"] + lag, T["ejectEnd"] + lag))

    # camera: watch the glass while the sheet lands and the lid shuts, then
    # drift down to the output tray as the copy comes out
    cam = B["cam"]
    aim = bpy.data.objects.new("CamAim", None)
    sc.collection.objects.link(aim)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    # the 9:16 cut (TASK-100): the aim lifted, so the machine sits low in the
    # tall frame with the copy's tray in its lower third, and half the drift,
    # so the machine stays whole as the copy comes out
    lift = Vector((0.0, 0.0, LIFT)) if VERTICAL else Vector()
    drift = Vector((-0.4, 0.9, -1.3)) * (0.5 if VERTICAL else 1.0)
    glass_c = Vector((-0.35, 0.3, 2.3)) + lift
    bay_c = Vector((-0.55, -1.4, 1.75)) + lift
    key(aim, 1, location=glass_c)
    key(aim, F(t_end - 0.4), location=glass_c)
    key(aim, F(t_end + 1.8), location=glass_c.lerp(bay_c, 0.75))
    if VERTICAL:
        # from higher and a little further back: the machine whole across the
        # narrow frame
        cam.location = cam.location + Vector((0.6, -1.2, 2.6))
    key(cam, 1, location=cam.location.copy())
    key(cam, F(t_end - 0.4), location=cam.location.copy())
    key(cam, F(t_end + 1.8), location=cam.location + drift)
    key(cam.data, 1, lens=LENS0)
    key(cam.data, total, lens=LENS0 + 2.0)

    # ---- sound: a synthesised copier track built from THESE timings, so it is
    #      frame-accurate (copier_sfx.py sits next to this script)
    audio = None
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import copier_sfx
        audio = copier_sfx.write_wav(os.path.join(OUT, "copier_story.wav"), copier_sfx.story(
            seconds=seconds, land=T["land"], lid_start=T["lidStart"], lid_hit=T["lidHit"],
            lid_bounce=T["lidBounce"], lid_settle=T["lidSettle"], beep_at=T["beep"],
            t0=t0, passes=passes, per=per, eject_start=T["ejectStart"], eject_end=T["ejectEnd"], ejects=ejects))
        ed = sc.sequence_editor_create()
        strips = ed.strips if hasattr(ed, "strips") else ed.sequences      # 4.4+ renamed it
        strips.new_sound("CopierSFX", audio, 1, 1)
        sc.render.ffmpeg.audio_codec = "AAC"
        sc.render.ffmpeg.audio_bitrate = 192
        print("sound track:", audio)
    except Exception as e:                  # no copier_sfx.py, or a Blender build without audio
        print("sound track skipped:", e, "(mux copier_story.wav yourself if it was written)")

    if B["start_label"] is not None:        # Flipcopy: the app's START, flat to the screen
        face_the_camera(B, F(T["land"]))
    if STILL is not None:                   # Flipcopy: one frame, for a look
        sc.frame_start = sc.frame_end = F(float(STILL))
    s = sc.render.image_settings
    if TRANSPARENT:
        # Flipcopy: RGBA frames only - the promo composites them over exactly the
        # ground with ffmpeg (an MP4 has no alpha, and a ground rendered in here
        # would pass through the view transform and shift)
        sc.render.filepath = os.path.join(OUT, "frames", "frame_")
        try:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "copier_story.blend"), copy=True)
        except Exception:
            pass
        if not bool(arg("no-render", False)):
            bpy.ops.render.render(animation=True, scene=sc.name)
        print("prints:", orig_png, copy_pngs, "source:", kind)
        return
    if bool(arg("keep-frames", False)):
        sc.render.filepath = os.path.join(OUT, "frames", "frame_")
        bpy.ops.render.render(animation=True, scene=sc.name)
    if hasattr(s, "media_type"):
        s.media_type = "VIDEO"
    s.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.filepath = os.path.join(OUT, "copier_story.mp4")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "copier_story.blend"), copy=True)
    except Exception:
        pass
    if not bool(arg("no-render", False)):
        bpy.ops.render.render(animation=True, scene=sc.name)
    print("prints:", orig_png, copy_pngs, "source:", kind)

def main():
    os.makedirs(OUT, exist_ok=True)
    B = build()
    if ANIMATE:
        animate(B)
    elif bool(arg("icon-only", False)):        # Flipcopy: just the icon still
        render_icon_still(B)
    else:
        render_ui_layers(B)
    print("FREALLY_FX_DONE", OUT)

main()
