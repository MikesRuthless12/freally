import bpy, sys, os
args = sys.argv[sys.argv.index("--")+1:]
blend, out, frames = args[0], args[1], [int(f) for f in args[2].split(",")]
w, h, spp = int(args[3]), int(args[4]), int(args[5])
# never run Python embedded in the .blend (Gemini's review, S-1): render only
bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False, use_scripts=False)
sc = bpy.data.scenes["FX_CopyMachine"]
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.cycles.samples = spp
s = sc.render.image_settings
if hasattr(s, "media_type"): s.media_type = "IMAGE"
s.file_format = "PNG"
os.makedirs(out, exist_ok=True)
for f in frames:
    # an ANIMATION render of a one-frame range evaluates the keyframes for that frame
    sc.frame_start = sc.frame_end = f
    sc.render.filepath = os.path.join(out, "f")
    bpy.ops.render.render(animation=True, scene=sc.name)
print("STILLS_DONE")
