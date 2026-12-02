# Legal review — the Freally playbook

Kept under the owner's rule *Always legal, always disclosed* (2026-11-30). Claude is not a lawyer: this records
what was checked, against which licence or rule, and what was done. It is clean by construction: the owner's own
work, others' only under a licence that already allows GPL-3.0, everything disclosed.

## The register (2026-12-01)

| What | Verdict | Why |
|---|---|---|
| The guides (`01-…`–`17-…`), `RECOVERY.md`, `recovery/` | cleared | the owner's own writing; plain factual mentions of tools (Blender, Claude Code) only |
| `blender/*.py` | cleared | the owner's own scripts; they render with Blender (GPL) but ship none of it |
| `renders/` (hardware, meters, OS marks, copier, knob, lamp, orb) | cleared | rendered by the scripts above from the owner's own scenes; no third-party texture or model |
| `renders/sfx/ui/*.wav` | cleared | synthesised in code by `blender/ui_sfx.py`: no sample, no recording |
| `ui-kit/` | cleared | the owner's own code; its npm dependencies are fetched, not shipped here |
| `rust/` | cleared | the owner's own code |
| `.claude/skills/frontend-design/` | cleared | Anthropic's, Apache-2.0, its `LICENSE.txt` beside it (Apache-2.0 is compatible with GPL-3.0) |
| The Freally and Freally OS names and marks | kept back | the owner's brand: `TRADEMARKS.md` (GPL-3.0 § 7(e)) |

## The history (every commit, every branch)

- **Removed from every commit on 2026-12-01, the owner's yes:** `.claude/skills/dark-luxury-design/`, a design
  skill downloaded from someone else, with no licence and no author. A verified bundle of the repository as it was
  is kept on the owner's machine (`Havoc Software\_rewrite-backups\2026-12-01\freally.bundle`); the skill stays
  on his disk, ignored.
- **Checked across the whole history (2026-12-01):** no secret or key (15 patterns); no personal data beyond the
  owner's commit email, which he has said may be public (2026-11-30); no sample-pack name; no real artist's or
  producer's name (the 2,352 names of MIDI Master's former roster, exact case).
- **2026-11-30:** every reference to another company's products and to the sample maker was taken out of chapters
  03 and 17 before they were committed.
- The owner's Windows user folder appears in paths in three guides; it is in the public `freally-os` too.

## The licence

GPL-3.0-only since 2026-12-01 (`LICENSE`, the manifests' `license` fields, `README.md`). Free, forever.
