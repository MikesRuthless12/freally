# The Freally playbook

How every Freally app gets its look: the Blender scripts that render the shared hardware (keys, knobs, faders,
sliders, switches, meters) and Freally OS's marks, the renders themselves in dark and light, the interface sounds,
the small UI kit that plays them, and the guides that walk through each piece, from setting up Blender to wiring a
render into an app. Every Freally app copies its set from here, byte for byte.

**Licence: [AGPL-3.0-only](LICENSE), dual-licensed.** Free for everyone, forever. A closed-source commercial
licence is available on request: freallyproducts@gmail.com.

| Path | What |
|---|---|
| `01-…`, `03-…`, `11-…` – `17-…` | the guides, one piece each, and the prompts that drive them |
| `blender/` | the scripts that render everything below (`fader.py`, `os_mark.py`, `ui_sfx.py`, …) |
| `renders/hardware/`, `renders/meters/`, `renders/os/` | the renders, dark and light, with their manifests |
| `renders/sfx/ui/` | the interface sounds, synthesised in code by `blender/ui_sfx.py` (no samples, no recordings) |
| `ui-kit/` | a small web demo of the effects (the print, the gear knob, the heat orb) |
| `rust/` | a stand-alone check crate for the effects' bridge files |
| `RECOVERY.md`, `recovery/` | how this folder was rebuilt after it was lost on 2026-11-26 |

Everything here is the owner's own work: written, rendered and synthesised for Freally. No purchased sample, loop
or asset is in it, and no real person's name.

## Licence

Copyright (C) 2026 Mike Weaver.

- **Everything here** is free software: you can redistribute it and/or modify it under the terms of the GNU
  Affero General Public License, version 3 only ([`LICENSE`](LICENSE)). It comes with no warranty.
- **Dual licensing.** Whoever shares a changed version, or lets people use one over a network, offers them its
  source under the same licence. For anyone who wants to use it in a closed-source product instead, a
  commercial licence is available on request from freallyproducts@gmail.com; it covers the author's own work
  only, never third-party parts or the Freally names and icons. Versions published before 2026-12-04 stay
  GPL-3.0-only. Code from others can't be merged until a contributor licence agreement exists
  ([`CONTRIBUTING.md`](CONTRIBUTING.md)).
- **`.claude/skills/frontend-design/`** is Anthropic's, under the Apache License 2.0, with its licence beside it.
- **The Freally name, the Freally and Freally OS marks and icons** are not covered by the licence
  ([`TRADEMARKS.md`](TRADEMARKS.md)).

Free, forever: no paid tier, no ads, nothing to buy.
