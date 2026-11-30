# 01 — Setup: Blender, folders, and how a render becomes a plugin UI

Do this once. Every other guide assumes it.

## Step 1: Install Blender (free)

1. Go to **blender.org/download** and install the current version. **4.2 LTS or newer** works. The scripts here were tested on 4.2 and 5.0. Steam and the Microsoft Store versions work too.
2. Note where `blender.exe` lives. The default is:
   `C:\Program Files\Blender Foundation\Blender 5.0\blender.exe` (the version number in the folder name changes).
3. Turn on your GPU so renders take seconds, not minutes:
   **Edit → Preferences → System → Cycles Render Devices**. Choose **OptiX** (NVIDIA RTX), **CUDA** (older NVIDIA), **HIP** (AMD) or **oneAPI** (Intel Arc), tick your card, and close. (On a Mac it's **Metal**.)
4. Optional, so you can type `blender` in a terminal: add that folder to your PATH (Windows search → "Edit the system environment variables" → Environment Variables → Path → New).

## Step 2: The folder layout (per product)

Put art next to the code that uses it, so a coding agent can rebuild it:

```
<your product repo>/
  art/
    blender/          ← copies of the scripts from Freally/blender/ (tweak per product)
    renders/          ← raw output (PNG masters) - add to .gitignore if large
  public/ui/          ← the files the webview actually loads (WebP/PNG + JSON anchors)
  src/fx/             ← copy of Freally/ui-kit/src/fx/
```

In MIDI Master, the webview serves everything under `dist/`, which Vite fills from `public/`. It's embedded by `include_dir!` in `plugin/src/editor.rs`. So anything you drop in `public/ui/` ships automatically. **Watch the binary size:** `include_dir!` compiles every byte into the plugin. Keep assets as WebP, sized for 2× the display size, and no bigger (see `18`).

## Step 3: Running a script. Pick one of three ways

**A. From a terminal (best: repeatable, and Claude Code can do it for you)**

```bat
"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b --factory-startup ^
  --python "C:\Users\miken\Desktop\Havoc Software\Freally\blender\gear_knob.py" ^
  -- --out "C:\Users\miken\Desktop\Havoc Software\Freally\renders\my_knob" --gpu
```

- `-b` = no window (background). `--factory-startup` = ignore your personal Blender settings.
- Everything after the lone `--` goes to the script (`--out`, `--gpu`, `--size`, `--samples`, `--accent`…).
- The scripts **never touch your open scene**. Each builds its own new scene, e.g. `FX_GearKnob`.

**B. Inside Blender (to watch it build)**
1. Open Blender and click the **Scripting** tab at the top.
2. In the Text Editor, click **Open** and pick the `.py` file.
3. Edit the settings at the top if you like (`OUT`, `SIZE`, `ACCENT`…).
4. Press **Run Script** (▶) or **Alt+P**. When it finishes, switch the scene selector (top-right) to `FX_...` to look around, tweak, and press **F12** to render.

**C. Let Claude drive Blender live (optional)**
Blender's developers publish an official **Blender connector** for Claude. In Claude Desktop, go to **Customize → Connectors**, search for **Blender** and choose **Add**. Then open the Blender MCP Server page and drag its install link into Blender twice to install the add-on. Finally, in **Edit → Preferences → Add-ons → BlenderMCP**, start the MCP server. It needs Blender 4.2+ running on the same computer, and it also works with Claude Code. It's great for "look at my scene and fix the lighting". For builds you want to repeat, keep using the scripts (way A).

## Step 4: Render settings that matter for UI art

| Setting | Where | Use |
|---|---|---|
| Engine | Render tab → Render Engine | **Cycles** (real reflections; the scripts set it) |
| Transparent background | Render tab → Film → **Transparent** | always on for UI layers |
| Colour | Render tab → Color Management → View Transform | **Standard** for brand colours that must match your hex exactly (knobs, keys). **Khronos PBR Neutral** or **AgX** for product shots (printer, copier) |
| Size | Output tab → Resolution | **2× the CSS size you display** (a 256 px knob gets 512 px frames) |
| Format | Output tab → File Format | PNG, RGBA, 8-bit for masters; convert to **WebP** to ship |
| Denoise | Render tab → Sampling → Denoise | on for colour layers; **off for data passes** (it blurs data) |

## Step 5: The five kinds of layer (learn these once)

1. **Still layers.** A shadow, a background, a device body. You place them and never change them.
2. **Sprite frames / atlas.** The same object at N angles or states, packed in a grid. The UI picks the frame for the current value. Used for the gear knob and the copier lid.
3. **Data passes.** Not colours but *numbers* stored in pixels (crack mask, "ignite order"). A shader turns them into live effects. Render them with View Transform **Raw** and no denoise. Used for the orb.
4. **Anchors (JSON).** Where things landed in the image, in pixels: a screen's four corners, a slot line, key outlines. The script projects 3D points through the camera (`world_to_camera_view`). The UI uses them to put live HTML exactly on the render (`homography.ts` → CSS `matrix3d`).
5. **Holdout mattes.** A white card where something *could* be (a sheet of paper), rendered with everything else marked **Holdout**. Its alpha is exactly the visible area, occlusion included. The UI uses it as a CSS `mask-image`. Used for the copier.

## Step 6: Put the UI kit in a product

1. Copy `Freally/ui-kit/src/fx/` into your product's `src/fx/`.
2. Copy the rendered assets into `public/ui/<effect>/`.
3. Use a component, for example `<GearKnob paramId="wash" meta={meta} assetsBase="./ui/gear_knob" />`.
4. Do the Rust side once per product. It's in `16-Wiring-to-Rust.md`: the `param_*`/`ui_frame` commands and handing `GuiContext` to your `/__rpc` handler.

## Step 7: Check your work the way this folder was checked

- `npm run typecheck`, then `npm run build`.
- Playwright screenshots at 0 %, 50 % and 100 % of every control. MIDI Master already runs Playwright, so add them to `e2e/gallery.spec.ts`. For headless WebGL, launch Chromium with `--use-angle=swiftshader --enable-unsafe-swiftshader`.
- `cargo check` for your plugin crate.
