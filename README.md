# Sketch KMP

**Author:** FALL GT KMP (KMP = Kreative Mechanic Project)  
**Version:** 0.63.0  
**License:** GNU GPL v3 or later (see [LICENSE](LICENSE))  
**Minimum Blender version:** 4.2.0  
**Repository:** https://github.com/FallGTKMP/Sketch-KMP  
**Bug reports and ideas:** https://github.com/FallGTKMP/Sketch-KMP/issues  
**Contact:** https://github.com/FallGTKMP

A parametric CAD sketch for Blender. This file is a map of the add-on: it tells you **where everything lives**, so you
do not have to read the code blind. Every file starts with a one-line description, and so does every function.

## Installation

1. Download the latest ZIP from the [releases page](https://github.com/FallGTKMP/Sketch-KMP/releases) (or from the
   repository's **Code > Download ZIP** button).
2. In Blender, open **Edit > Preferences > Get Extensions** and choose **Install from Disk** in the top-right menu.
3. Select the ZIP archive and enable the extension if Blender does not enable it automatically.

Sketch KMP pairs well with [Orbit Gizmo Cube](https://github.com/FallGTKMP/Orbit-Gizmo-Cube), which can keep both
add-ons on the same language. It is not required.

## The 5 folders

| Folder | What it is for | Uses Blender |
|---|---|---|
| `core/` | The **brain**: sketch data, math, the solver and the session | barely |
| `tools/` | What each tool and each button **does** | only `actions`, `finish` and `operators` |
| `properties/` | The **settings** and values (Sidebar and Preferences) | yes |
| `ui/` | Everything you **see**: ribbon, radial menu, dimensions, panels, icons, colors | yes |
| `registration/` | **Registering** and unregistering the add-on in Blender | yes |

### core/ (the brain)
- `constants.py` - names, tool lists, constraints, sizes
- `geometry_2d.py` - intersections, tangents, arcs
- `units.py` - "12 mm" to Blender units and back
- `sketch.py` - the data: points, lines, circles, arcs and constraints
  - `sketch_regions.py` - finds the closed **areas** (including holes)
  - `sketch_anchor.py` - what is anchored to the origin (white) and what is free (red)
  - `sketch_sampling.py` - the segments of each curve
- `solver.py` - makes dimensions and constraints hold
- `trim_cuts.py`, `trim.py`, `trim_path.py` - Trim (step by step and by drawn path)
- `plane.py` - the sketch plane and mapping the mouse onto the plane
- `session.py` (+ `session_view.py`, `session_history.py`) - what the sketch remembers while you edit it
- `tool_state.py` - the clicks already made with a half-finished tool

### tools/ (what the buttons do)
- `point.py`, `line.py`, `circle.py`, `arc.py`, `slot.py`, `rectangle.py` - **one tool per file**
- `router.py` - receives each click and decides which tool handles it (also the preview)
- `state.py` - how many clicks each tool needs and what can be typed
- `constraints.py`, `dimension.py` - creating constraints and dimensions
- `finish/` - **how the sketch ends**: sketch object, face, new face on the mesh and Face Cut
- `actions/` - **what the mouse and keyboard do** (one task per file: drag, trim, radial menu, fields...)
- `operators/` - the Blender operators (the "buttons" Blender knows about)

### properties/
- `settings.py` - plane, resolution, snapping, polygon, cut quads
- `dimensions.py` - list of dimensions and segments of the selected curve
- `keymap_key.py` - the dimension key (Tab) / `preferences.py` - the Preferences window

### ui/
- `theme.py` colors - `icons.py` icons - `gpu_draw.py` drawing helpers
- `ribbon_draw.py` the ribbon - `pie_draw.py` the radial menu - `dialog_draw.py` the dialogs
- `view_3d.py` what is drawn in 3D - `overlay.py` the 2D layer - `dimension_draw.py` the dimensions - `live_draw.py` the live measurement
- `layout/` - **where each button goes** (the same calculation is used for drawing and for detecting the click)
- `panels.py` Sidebar - `header_button.py` header button

## Where do I change...

| I want to change... | File |
|---|---|
| A color | `ui/theme.py` |
| The text or order of the ribbon buttons | `core/constants.py` |
| The position or size of the ribbon | `ui/layout/ribbon.py` |
| The radial menu sectors | `core/constants.py` (`PIE` list) and `ui/layout/pie.py` |
| The dimension key | Add-on Preferences, or `registration/keymap.py` |
| What a click does with the Line tool | `tools/line.py` |
| The three-point, center, tangent or dynamic arc | `tools/arc.py` |
| The 5 slots and their constraints | `tools/slot.py` |
| 45° plane from edges (Pick Edge, several) or a vertex (Pick Vertex) | `core/plane_geo.py`, `tools/actions/plane_pick.py` |
| Select / Select Constraints, box selection, deleting constraints | `tools/actions/box_select.py`, `tools/actions/select_drag.py` |
| Dynamic drag (geometry linked by constraints moves live) | `tools/actions/select_drag.py` (`live_solve`) |
| How Trim cuts | `core/trim.py` and `core/trim_path.py` |
| How closed areas are detected | `core/sketch_regions.py` |
| When geometry is red or white | `core/sketch_anchor.py` |
| How dimensions are solved | `core/solver.py` |
| Face Cut / Create New Face | `tools/finish/mesh_output.py` and `quad_topology.py` (on Multiple Planes: `surface_cut.py`) |
| Sketch / Face object in Object Mode | `tools/finish/object_output.py` |
| Live booleans (Boolean modes, Edit Boolean box) | `live_cut/` (cutter mesh: `live_cut/prism.py`) |
| Press solid (extruded solid that follows its sketch, Edit Press Solid box) | `press_solid/` (it reuses `live_cut/prism.py`) |
| Which keys are accepted and which are blocked | `tools/actions/events.py` |
| A Sidebar value | `properties/settings.py` |
| The Sidebar panels | `ui/panels.py` |

## How a click travels

1. `tools/actions/events.py` receives the event and decides whether it handles it.
2. `tools/actions/ribbon_buttons.py` checks whether you pressed a button; if not, `click_tools.py` treats it as a click
   in the viewport.
3. `tools/router.py` hands the click to the tool (`line.py`, `arc.py`...), which creates the shape in the `Sketch`.
4. `core/solver.py` enforces the dimensions and `core/session.py` signals that something changed.
5. `ui/` redraws everything.

## Adding a new tool

1. Create `tools/my_tool.py` with a function `make_my_tool(sk, st, pts)` that creates the shape in `sk`.
2. Register it in `MAKERS` in `tools/router.py`.
3. Set how many clicks it needs in `NEEDED` (`tools/state.py`).
4. Add its button in `core/constants.py` and its icon in `ui/icons.py`.

## Golden rule

- `core/` is the foundation: it imports nothing from `ui/`. Only the session (`session.py` and `session_view.py`)
  queries `properties/` and `tools/`, and it does so **inside functions** (deferred imports) to avoid cycles.
- `ui/` only uses the pure part of `tools/` (fields and preview), never `tools/actions` or `tools/operators`.
- `tools/actions` and `tools/operators` do use `ui/` (to start and stop drawing) and `properties/`.
- `registration/` comes last: it gathers everything and registers it.

## Default shortcuts inside the sketch (all can be remapped in Preferences > Add-ons > Sketch KMP)

| Key | Does |
|---|---|
| L / R / C / A / S / P / W | Line / Rectangle / Circle / Arc / Slot / Polygon / Spline |
| 1 / 2 / 3 / 4 | Select / Select Constraints / Select Dimensions / Select Special |
| X | Construction: with something selected, turns it into construction geometry; select it again and X turns it back to normal |
| Ctrl+Y | Outside the sketch: animated ring Sketch Discrete / Sketch Continuous, then the plane ring (XY, XZ, YZ, View, Pick Face/Edge/Vertex, rigid, Unfold, Project). Inside: changes the type of the current one |
| Tab | Next dimension (never changes mode) |
| Delete, Ctrl+Z, Ctrl+Shift+Z | Delete, undo, redo |
| Right click | Radial menu (Esc closes it) |

Scale (MODIFY group, next to Rotate): select, press Next, set the base point, then move the cursor or type the factor
with Tab (2 = double).

## License

Free software under the **GNU GPL v3 or later** ([LICENSE](LICENSE)). Credits and notices in [NOTICE.md](NOTICE.md);
ethical request in [ETHICS.md](ETHICS.md); name and logo in [TRADEMARK.md](TRADEMARK.md); how to contribute in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Privacy and contact

Sketch KMP does not connect to the internet and does not collect or send any data. Everything you draw stays in your
Blender file.

- Source code: https://github.com/FallGTKMP/Sketch-KMP
- Bugs and feature requests: https://github.com/FallGTKMP/Sketch-KMP/issues
- Maintainer (FALL GT KMP): https://github.com/FallGTKMP
- Security: [SECURITY.md](SECURITY.md). Conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
