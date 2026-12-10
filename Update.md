# Update

## Lite 0.1.1
- **Live Boolean on curved surfaces (Multiple Planes).** It used to refuse with "needs a flat plane". Now the cutter
  wraps onto the surface with as little geometry as possible: its floor and walls follow the faces of the surface
  (one piece per face it touches, a point only where it crosses an edge of the mesh), also with chamfer / fillet /
  arc edges, so a low-poly mesh stays low-poly and easy to edit. **Project** cuts straight along the projection direction (like a
  drill); **Unfold** follows the surface normal (like an engraving wrapped on a cylinder). Chamfer / fillet / arc
  edges, holes, Join and the depth drag work the same as on a flat plane. The saved Sketch object stays on the surface.
- Unfold on a surface that curves in two directions (a sphere) cannot close the shape: it now says so and suggests
  Project, instead of making a broken cut.
- Fixed a cutter that could come out inside-out and remove nothing.
- **Segments of the selected curve in the Tool Settings header.** One circle, arc or ellipse: its segment count
  (drag it or double-click to type it). One spline: a header button opens the segments of each of its curves
  (- / + or click the value to type it).
- **Pick Face** aligns the sketch plane with the edges of the face (on spheres, cylinders and tilted faces it no
  longer comes out rotated). On standing faces the sketch's Y axis points up.
- **Edit Sketch works on curved-surface sketches** (Multiple Planes): the surface is saved with the sketch, the edit
  opens on it and the cut follows the changes. (Curved sketches made with 0.1.0 have no saved surface: draw them again.)
- **Edit Boolean** also opens with the target object or the cut's sketch selected (the cutter is usually hidden).
- If a finish choice fails, the warning is shown like Blender's own and the choices open again.

## Lite 0.1.0
First release of **Sketch KMP Lite**, the edition for Blender Extensions. Its numbering is separate from the full (Pro) edition.
Changes requested by the Blender Extensions review: the add-on now uses Blender's own interface instead of custom
drawn UI elements.
- The custom ribbon is gone: the sketch tools are native **workspace tools** in the toolbar (T), grouped with their
  variants, with toolbar icons drawn in Blender's tool-icon style. They only appear while a sketch is open.
- Right click, Ctrl+Y (sketch type), the plane choice and "hold a key for its variants" are native **pie menus**.
- A **Sketch** menu in the viewport header lists every command (also found by F3 search). The custom search box was removed.
- Tool options (Mirror, Fillet, Polygon, Move / Rotate / Scale, patterns) are native buttons in the **Tool Settings**
  header and the sidebar panel **Tool Options**, instead of a floating box.
- Typed measurements (Tab) are shown in the viewport **header**, like Blender's G / R / S, instead of a popup box.
  Hints and messages are shown in the **status bar**.
- Finish / Exit / "how to finish" / Boolean modes are native menus instead of custom dialogs.
- Edit Boolean is a native popup with the same settings as the Live Boolean panel; the live-boolean depth is shown in
  the header.
- Curve and spline segments moved to the sidebar (Sketch Options > Curves).
- All user-facing text is English by default; translations (Spanish, Portuguese, Swahili) use Blender's translation
  system. The add-on's own language option and the icon / animation options were removed.
- Constraint and pattern marks on the sketch are drawn from vector data; no images are loaded into the .blend file.
