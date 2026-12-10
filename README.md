# Sketch KMP Lite

> **Sketch KMP Lite** is the edition published on the Blender Extensions platform: it uses only Blender's own
> interface (toolbar tools, gizmos, pie menus, menus and panels).

**Author:** FALL GT KMP (KMP = Kreative Mechanic Project)  
**Version:** 0.1.1 (Lite)  
**License:** GNU GPL v3 or later (see [LICENSE](LICENSE))  
**Minimum Blender version:** 4.2.0  
**Repository:** https://github.com/FallGTKMP/Sketch-KMP/tree/lite (Lite edition; the full edition is on the main branch)  
**Bug reports and ideas:** https://github.com/FallGTKMP/Sketch-KMP/issues  
**Contact:** https://github.com/FallGTKMP

A parametric CAD sketch for Blender. This file is a map of the add-on: it tells you **where everything lives**, so you
do not have to read the code blind. Every file starts with a one-line description, and so does every function.

## Installation

1. Download the latest ZIP from the [releases page](https://github.com/FallGTKMP/Sketch-KMP/releases) (Lite releases are tagged `lite-...`) (or from the
   repository's **Code > Download ZIP** button).
2. In Blender, open **Edit > Preferences > Get Extensions** and choose **Install from Disk** in the top-right menu.
3. Select the ZIP archive and enable the extension if Blender does not enable it automatically.

Sketch KMP pairs well with [Orbit Gizmo Cube](https://github.com/FallGTKMP/Orbit-Gizmo-Cube) (both can share the
same color theme). It is not required.

## How to use

- Start a sketch with **Ctrl+Y** (pie menu: Discrete / Continuous, then the plane), the **Sketch KMP** button in the
  viewport header, or the **Sketch KMP** tab of the sidebar (N).
- While a sketch is open, its tools appear in Blender's **toolbar (T)**: Select, Line, Rectangle, Circle, Arc, Slot,
  Polygon, Spline, Point, Trim, Move / Rotate / Scale / Offset, Fillet, Mirror, patterns, Dimension, Constraints and
  Project. Press and hold a tool button (or its key) to pick a variant.
- The **Sketch** menu in the viewport header has every command, so Blender's search (**F3**) finds them too.
- Options of the active tool (Mirror, Fillet, Polygon, patterns...) are in the **Tool Settings** header and in the
  sidebar panel **Tool Options**.
- **Right click** opens the sketch pie menu; **Tab** lets you type a measurement, shown in the header like Blender's
  own G / R / S. Hints are shown in the status bar.

## Languages

All text is in English by default. Spanish, Portuguese and Swahili translations use Blender's own translation
system: turn on **Edit > Preferences > Interface > Translation** and pick your language.

## The 5 folders

| Folder | What it is for | Uses Blender |
|---|---|---|
| `core/` | The **brain**: sketch data, math, the solver and the session | barely |
| `tools/` | What each tool and each button **does** | only `actions`, `finish` and `operators` |
| `properties/` | The **settings** and values (Sidebar and Preferences) | yes |
| `ui/` | What you **see**: the sketch drawing (dimensions, constraint marks) and the native Blender UI (toolbar tools, pie menus, menus, panels) | yes |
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
- `actions/` - **what the mouse and keyboard do** (one task per file: drag, trim, pie menus, typed fields...)
- `operators/` - the Blender operators (the "buttons" Blender knows about)

### properties/
- `settings.py` - plane, resolution, snapping, polygon, cut quads
- `dimensions.py` - list of dimensions and segments of the selected curve
- `keymap_key.py` - the dimension key (Tab) / `preferences.py` - the Preferences window

### ui/
- `theme.py` colors - `icons.py` icons - `gpu_draw.py` drawing helpers
- `native/` - the **native Blender UI**: `toolbar.py` sketch tools in the toolbar (T), `menus.py` pie menus and the Sketch menu,
  `ops.py` the operators they call, `tool_settings.py` tool options (Tool Settings header and sidebar), `feedback.py` status bar and header text
- `view_3d.py` what is drawn in 3D - `overlay.py` the 2D layer - `dimension_draw.py` the dimensions - `live_draw.py` the live measurement
- `pbox_draw.py` marks of the active tool on the sketch (mirror axes, picked corners, pattern preview)
- `layout/` - the choices when finishing a sketch (Finish, Exit, how it leaves, Boolean modes)
- `panels.py` Sidebar - `header_button.py` header button

## Where do I change...

| I want to change... | File |
|---|---|
| A color | `ui/theme.py` |
| The tools and their order in the toolbar | `ui/native/toolbar.py` (`groups`) and `core/constants.py` |
| A toolbar icon | `dev_tools/make_tool_icons.py` (writes `assets/tool_icons/*.dat`) |
| The right-click pie menu | `ui/native/menus.py` (`ARCH_MT_pie_main`) |
| The Sketch menu in the header | `ui/native/menus.py` (`ARCH_MT_sketch`) |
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
| Which keys are accepted and which are blocked | `tools/actions/events.py` |
| A Sidebar value | `properties/settings.py` |
| The Sidebar panels | `ui/panels.py` |

## How a click travels

1. `tools/actions/events.py` receives the event and decides whether it handles it.
2. `tools/actions/ribbon_buttons.py` checks dimension labels and plane picking; otherwise `click_tools.py` treats it as
   a click with the active tool (chosen in the toolbar, a menu or with a key).
3. `tools/router.py` hands the click to the tool (`line.py`, `arc.py`...), which creates the shape in the `Sketch`.
4. `core/solver.py` enforces the dimensions and `core/session.py` signals that something changed.
5. `ui/` redraws everything.

## Adding a new tool

1. Create `tools/my_tool.py` with a function `make_my_tool(sk, st, pts)` that creates the shape in `sk`.
2. Register it in `MAKERS` in `tools/router.py`.
3. Set how many clicks it needs in `NEEDED` (`tools/state.py`).
4. Add it in `core/constants.py`, its toolbar group in `ui/native/toolbar.py` and its icon in `ui/icons.py`
   (then run `dev_tools/make_tool_icons.py`).

## Golden rule

- `core/` is the foundation: it imports nothing from `ui/`. Only the session (`session.py` and `session_view.py`)
  queries `properties/` and `tools/`, and it does so **inside functions** (deferred imports) to avoid cycles.
- `ui/` only uses the pure part of `tools/` (fields and preview), never `tools/actions` or `tools/operators`.
- `tools/actions` and `tools/operators` do use `ui/` (to start and stop drawing) and `properties/`.
- `registration/` comes last: it gathers everything and registers it.

## Default shortcuts inside the sketch (all can be remapped in Preferences > Add-ons > Sketch KMP)

| Key | Does |
|---|---|
| L / R / C / A / S / P / W | Line / Rectangle / Circle / Arc / Slot / Polygon / Spline (hold the key: pie menu with its variants) |
| 1 / 2 / 3 / 4 | Select / Select Constraints / Select Dimensions / Select Special |
| X | Construction: with something selected, turns it into construction geometry; select it again and X turns it back to normal |
| Ctrl+Y | Outside the sketch: pie menu Sketch Discrete / Sketch Continuous, then the plane pie menu (XY, XZ, YZ, View, Pick Face/Edge/Vertex, rigid, Unfold, Project). Inside: changes the type of the current one |
| Tab | Type a measurement (shown in the header, like Blender's G / R / S); Tab again = next one. Never changes mode |
| Delete, Ctrl+Z, Ctrl+Shift+Z | Delete, undo, redo |
| Right click | Sketch pie menu (Finish, Dimension, constraints, Select, Sketch Mode) |

Scale (MODIFY group, next to Rotate): select, press Next, set the base point, then move the cursor or type the factor
with Tab (2 = double).

## License

Free software under the **GNU GPL v3 or later** ([LICENSE](LICENSE)). Credits and notices in [NOTICE.md](NOTICE.md);
ethical request in [ETHICS.md](ETHICS.md); name and logo in [TRADEMARK.md](TRADEMARK.md); how to contribute in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Privacy and contact

Sketch KMP does not connect to the internet and does not collect or send any data. Everything you draw stays in your
Blender file.

- Source code (Lite): https://github.com/FallGTKMP/Sketch-KMP/tree/lite
- Bugs and feature requests: https://github.com/FallGTKMP/Sketch-KMP/issues
- Maintainer (FALL GT KMP): https://github.com/FallGTKMP
- Security: [SECURITY.md](SECURITY.md). Conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
