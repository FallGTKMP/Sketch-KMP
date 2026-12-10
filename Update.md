# Update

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
