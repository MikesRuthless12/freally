
⟦RECOVERY: 16384 bytes of this file could not be recovered here⟧
 floor.hide_render = False
    render_to(sc, os.path.join(OUT, "shadow.png"))
    for o in kids:
        o.visible_camera = True

    cols = 4
    rows = pack_atlas(frame_paths, cols, os.path.join(OUT, "body_atlas.png"))
    for name in ("body_atlas.png", "pointer.png", "shadow.png"):
        to_webp(sc, os.path.join(OUT, name))
    meta = {
        "frames": FRAMES, "cols": cols, "rows": rows, "framePx": SIZE,
        "scallops": SCALLOPS, "periodDeg": period, "stepDeg": step,
        "frameDirection": "clockwise", "accent": "#" + ACCENT,
        "files": {"atlas": "body_atlas.webp", "pointer": "pointer.webp", "shadow": "shadow.webp"},
    }
    with open(os.path.join(OUT, "gear_knob.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("FREALLY_FX_DONE", OUT)

main()
