# Sheer Nylon Tear & Wetness Demo

Interactive WebGL (Three.js PBR) sheer black nylon tights tear, stretch paleness, ladder run, and wetness demo exported from Blender, published side-by-side with the target reference video so anyone can test it and help improve it.

## Live Demo

- **Interactive Demo + Reference Video:** [https://premlalpritish-wq.github.io/nylon-tear-demo/](https://premlalpritish-wq.github.io/nylon-tear-demo/)
- **Direct Reference Video:** [reference.mp4](https://premlalpritish-wq.github.io/nylon-tear-demo/reference.mp4)

## Goal

Recreate the core visual effect from `reference.mp4` using a cheap shader/attribute trick (no heavy cloth simulation or fluid simulation):
- Sheer black nylon showing warm skin underneath
- Pulling/stretching turns fibers pale under tension before tearing
- Irregular holes with curled rims, stray threads, and vertical ladder runs
- Wet areas darken, turn glossier/more transparent, and form drip rivulets

## Controls

- **Interaction Modes:**
  - `Pull & Tear` — left-drag on either leg to stretch and snap/tear the nylon
  - `Slash / Snag` — draw snags and ladder runs directly onto the mesh
  - `Wet / Drip` — paint glossy wet rivulets onto the nylon
  - `Orbit Camera` — left-drag to orbit (right-drag always orbits, scroll zooms)
- **Leg Motion:** `Playful`, `Cross Step`, `Gentle`, `Pause`
- **Camera Angle:** `Knee`, `Full Legs`, `3/4 View`
- **Sliders:** `Tear Amount`, `Wet Amount`, `Sheerness`, `Brush Size`
- **Demo & Reset:** `Play Demo`, `Reset Tights`, `Reference Video` (toggleable corner PiP player)

## Project Files

- `index.html` / `nylon_tear_interactive.html` — self-contained Three.js r170 interactive WebGL demo (embeds `nylon_legs.glb` as base64)
- `reference.mp4` — target reference video shown in the floating drawer
- `nylon_tear_demo.blend` — Blender 5.3.1 Eevee-only scene (`23,400` tris, Geometry Nodes Simulation Zone + procedural nylon material)
- `nylon_legs.glb` — rigged 7-bone glTF export used by the WebGL demo
- `build_nylon_tear_demo.py` — idempotent Blender Python script that rebuilds `nylon_tear_demo.blend`
- `build_interactive_html.py` — Python script that packs `nylon_legs.glb` into `index.html` and `nylon_tear_interactive.html`

## Regenerating Locally

```bash
# Rebuild the interactive HTML files from nylon_legs.glb
python build_interactive_html.py

# Rebuild the Blender scene (Blender 5.3+)
blender --background --python build_nylon_tear_demo.py
```

## Looking for Help / Open Areas to Improve

This repo is shared publicly so anyone familiar with real-time cloth/fabric shaders, Blender Eevee shaders, or stylized/anime leg rendering can jump in, fork it, or suggest improvements:

- Matching the target reference video's art direction/shading feel (currently studio PBR `MeshPhysicalMaterial` + HDR softbox IBL; exploring closer stylized/anime shading and skin translucency)
- More convincing multi-strand snags, curved frayed threads, and ladder tension behavior
- More expressive, natural leg kinematics and lively posing
- Closer visual parity between the Blender Eevee scene (`nylon_tear_demo.blend`) and the Three.js WebGL shader
