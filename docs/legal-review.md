# Legal review — the Freally playbook

Kept under the owner's rule *Always legal, always disclosed* (2026-11-30). Claude is not a lawyer: this records
what was checked, against which licence or rule, and what was done. It is clean by construction: the owner's own
work, others' only under a licence that already allows the GPL-3.0 and so the AGPL-3.0 (§ 13 of both), everything disclosed.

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
| The Freally and Freally OS names and marks | kept back | the owner's brand: `TRADEMARKS.md` (AGPL-3.0 § 7(e)) |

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

## The licence: AGPL-3.0-only, with a commercial licence on request (2026-12-04)

- **What changed.** From 2026-12-04 the project's own code is under the GNU Affero General Public License,
  version 3 only (`LICENSE`, the text as gnu.org serves it). Every version published before then stays GPL-3.0-only, as it was published (the section below). The author also offers a closed-source
  commercial licence on request (freallyproducts@gmail.com), for anyone who wants to keep their changes
  closed; the playbook itself stays free for everyone. The owner's words: *"i want to ensure that anyone can
  modify it, but if they do they have to share their code"*; *"if they want my version then they have to
  contact me and buy a license from me"*; *"i am never planning on selling it"*; and for every repository,
  public and private: *"i want all my repos, public and private to adopt this dual-licensing"*.
- **Who can relicense.** Only the copyright holder. Every commit in this repository's history is the owner's
  (under his two author names) or written by Claude at his direction; no outside contribution has been merged.
  Checked 2026-12-04: all 16 commits on every branch are authored by Mike Weaver; the only co-author is Claude.
- **Outside contributions.** None accepted without a contributor licence agreement, since the commercial
  licence needs the author to hold the copyright of all of the code (`CONTRIBUTING.md`, said in the README).
  There is no CLA yet, so pull requests are closed unmerged and the change is asked for as an issue.
- **AI-written code (an open question, disclosed).** Much of the code was written by Claude (an AI) at the
  owner's direction. The US Copyright Office's report of 29 January 2025 (*Copyright and Artificial
  Intelligence, Part 2: Copyrightability*) says copyright needs human authorship: purely AI-generated
  material is not protected, prompts alone generally don't make one its author, and a human's creative
  selection, arrangement and changes can be (upheld in *Thaler v. Perlmutter*, D.C. Cir., March 2025). How
  far the owner's own authorship reaches in this repository is unsettled. It bears on how far the AGPL (or
  a commercial licence) can be enforced, not on anyone's right to use the code. So a commercial licence is
  offered *as is*, says the code was written with AI assistance under his direction, and promises no more
  than he holds; his direction and decisions are recorded in the roadmaps, handoffs and commits.
- **Third-party parts** keep their own licences (`.claude/skills/frontend-design/` (Anthropic's, Apache-2.0); the renders and sounds are the owner's own); a commercial licence covers the author's own code
  only, and never the Freally names or icons (`TRADEMARKS.md`, AGPL-3.0 § 7(e)). Every dependency's licence
  is one the AGPL-3.0 can include (GPL-3.0 code may be combined with it under § 13 of both). The Blender hardware set's renders, which every app syncs, are AGPL-3.0 with the rest (the owner's choice of 2026-12-04: the Freally name, logo and icons stay the brand, not licensed).
- **Where it is said:** `LICENSE`, the manifests (`AGPL-3.0-only`), the README's top line and its *Licence*
  section, `CONTRIBUTING.md`, `TRADEMARKS.md`, `rust/Cargo.toml` and `ui-kit/package.json`, and the changelog.

## The licence before 2026-12-04

GPL-3.0-only since 2026-12-01 (`LICENSE`, the manifests' `license` fields, `README.md`). Free, forever.

## The owner's personal addresses out of the history (2026-12-05)

- Rewritten on 2026-12-05 at the owner's word (*"let's go ahead and do the scrub for all my apps that are public ONLY right now for my personal email addresses"*; his rule of that morning: only freallyproducts@gmail.com appears in any repository). The one branch (`main`, 14 commits): the author and committer address that was his GitHub account's personal one (28 entries) is now freallyproducts@gmail.com. The files of every commit are unchanged; every commit id changed. The old history is kept as a verified bundle on the owner's PC (`_rewrite-backups\2026-12-05\address-scrub\`), never published, with a map from old ids to new. Every local copy on his PC was rewritten the same way and checked to carry no address, so nothing pushed later can bring one back. GitHub may keep the old commits reachable by their exact id for a while; nothing links to them, and there are no forks.
