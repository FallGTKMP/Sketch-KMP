# Update

## Lite 0.1.1
- **Live Boolean on curved surfaces (Multiple Planes, Unfold and Project).** It used to refuse with "needs a flat
  plane". Now the cutter wraps onto the surface: the depth follows the surface normal, so a cut on a cylinder keeps
  the same depth all around. Chamfer / fillet / arc edges, holes, Join and the depth drag work the same as on a
  flat plane. The saved Sketch object also stays on the surface.
- **Segments of the selected curve in the Tool Settings header.** Select one circle, arc or ellipse and its segment
  count appears in the header (drag it or double-click to type it). With one spline selected, a header button
  opens the segments of each curve of the spline: - / + or click the value to type it.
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
