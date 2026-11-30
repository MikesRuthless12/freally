
⟦RECOVERY: 4096 bytes of this file could not be recovered here⟧
Roughness", 0.08)
    try:
        # the glass's own sheen low, so unlit it reads dark; the coat keeps the glints
        set_in(p, ["Specular IOR Level", "Specular"], 0.2)
    except KeyError:
        pass
    try:
        set_in(p, ["Coat Weight", "Clearcoat"], 1.0)
        set_in(p, ["Coat Roughness", "Clearcoat Roughness"], 0.03)
    except KeyError:
        pass
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    set_in(lw, "Blend", 0.35)
    mr = nt.nodes.new("ShaderNodeMapRange")
    set_in(mr, "From Min", 0.0)
    set_in(mr, "From Max", 1.0)
    set_in(mr, "To Min", 1.0)      # facing: full strength (scaled per state below)
    set_in(mr, "To Max", 0.5)      # the rim: half of it
    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], sock(mr, "Value"))
    nt.links.new(mr.outputs["Result"], mult.inputs[0])
    nt.links.new(mult.outputs[0], sock(p, "Emission Strength"))
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    return m, p, mult

def fade_edges(path):
    """The shadow layer's alpha, faded to nothing before the frame's edge: the
    key light's shadow runs on past the frame, and a cut edge reads as a square
    on the page. Within the lamp's own reach the shadow is untouched."""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot((x + 0.5) / w - 0.5, (y + 0.5) / h - 0.5) / 0.5   # 1.0 at an edge's middle
    t = np.clip((0.97 - d) / 0.22, 0.0, 1.0)
    px[..., 3] *= t * t * (3.0 - 2.0 * t)                          # smoothstep
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path

def render_lamp():
    sc = fresh_scene("FX_Lamp", LAMP_PX, LAMP_PX)
    studio_lights(sc)
    # the bezel: a turned ring with a soft crown, its inner wall dropping to the cup
    bezel = link(sc, lathe("Bezel", [
        (LENS_R - 0.02, 0.16), (LENS_R, 0.30), (LENS_R + 0.04, 0.345),
        (1.0, 0.37), (1.09, 0.34), (BEZEL_R, 0.26), (BEZEL_R, 0.0),
    ]))
    bezel.data.materials.append(mat_bezel())
    # the reflector cup inside, under the lens
    cup = link(sc, lathe("Cup", [(0.0, 0.10), (0.5, 0.12), (LENS_R - 0.02, 0.17)]))
    cup.data.materials.append(mat_reflector())
    # the lens: a flattened dome seated in the bezel
    lens_mat, lens, strength = mat_lens()
    dome = link(sc, lathe("Lens", list(reversed(arc(LENS_R, 0.28, 0.36)))))
    dome.data.materials.append(lens_mat)
    # the light the lit lens throws on its own bezel
    ld = bpy.data.lights.new("Glow", "POINT")
    ld.shadow_soft_size = 0.4
    glow = link(sc, bpy.data.objects.new("Glow", ld))
    glow.location = (0, 0, 0.9)
    floor = shadow_catcher(sc)
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = FRAME_UNITS
    cam = link(sc, bpy.data.objects.new("Cam", cd))
    cam.location = (0, 0, 10)
    sc.camera = cam

    floor.hide_render = True
    pngs, colours = [], {}
    for name, hex_ in STATES:
        if hex_ is None:
            # near-black: the studio's key lamp lights even 1 % grey into a mid-grey
            set_in(lens, "Base Color", (0.002, 0.0022, 0.002, 1))
            set_in(lens, ["Emission Color", "Emission"], (0, 0, 0, 1))
            strength.inputs[1].default_value = 0.0
            ld.energy = 0.0
        else:
            c = hex_rgba(hex_)
            # ⚠ at most 1.0 where it faces the eye: brighter, the Standard view
            # clips the colour's strongest channel and green renders yellow
            set_in(lens, "Base Color", tuple(x * 0.2 for x in c[:3]) + (1,))
            set_in(lens, ["Emission Color", "Emission"], c)
            strength.inputs[1].default_value = 1.0
            ld.color = c[:3]
            ld.energy = 40.0
            colours[name] = "#" + hex_.lower()
        pngs.append(render_to(sc, os.path.join(OUT, f"lamp-{name}.png")))
    ld.energy = 0.0

    # the contact shadow alone: the lamp unseen, the world's light off, and the
    # key light alone casting it — the broad top light and the kicker threw a
    # penumbra out to the frame's edge, which the page showed as a faint square
    # round the lamp (Takelight's closeout, 2026-10-14)
    for o in (bezel, cup, dome):
        o.visible_camera = False
    floor.hide_render = False
    world_light(sc, 0.0)
    fill = [o for o in sc.collection.all_objects
            if o.type == "LIGHT" and o.name.split(".")[0] in ("Kicker", "Top", "Glow")]
    for o in fill:
        o.hide_render = True
    pngs.append(fade_edges(render_to(sc, os.path.join(OUT, "lamp-shadow.png"))))
    for o in fill:
        o.hide_render = False
    world_light(sc, 1.0)
    for o in (bezel, cup, dome):
        o.visible_camera = True
    for p in pngs:
        to_webp(sc, p)
    return {
        "variant": VARIANT,
        "bg": "#" + BG,
        "framePx": LAMP_PX,
        # the lamp's diameter, as a share of the frame
        "bodyShare": round(2 * BEZEL_R / FRAME_UNITS, 4),
        "states": [name for name, _ in STATES],
        "layers": {name: f"lamp-{name}.webp" for name, _ in STATES} | {"shadow": "lamp-shadow.webp"},
        "colours": colours,
    }

def main():
    os.makedirs(OUT, exist_ok=True)
    meta = render_lamp()
    with open(os.path.join(OUT, "lamp.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("FREALLY_FX_DONE", OUT)

main()
