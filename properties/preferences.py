# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Preferencias del addon (Edit > Preferences > Add-ons > Sketch KMP)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty

from ..core import constants
from ..ui import theme


def _on_theme(self, context):
    """Aplica el tema elegido y redibuja las vistas 3D."""
    theme.apply(self.theme)
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    except Exception:
        pass
    if self.sync_theme:                                   # el mismo tema en el Orbit Gizmo Cube
        try:
            for a in bpy.context.preferences.addons.values():
                o = a.preferences
                if o is not None and type(o).__name__ in ("OGC_Preferences", "VC_Preferences") and getattr(o, "sync_theme", True) and o.theme != self.theme:
                    o.theme = self.theme
        except Exception:
            pass


class ARCH_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__.rpartition(".")[0]    # el nombre del addon completo

    theme: EnumProperty(name="Theme", description="Colors of the sketch drawing (points, constraint marks, dimensions)",
                        items=theme.THEME_ITEMS, default="KMP", update=_on_theme)
    sync_theme: BoolProperty(name="Sync theme with Orbit Gizmo Cube", default=True,
                             description="Changing the theme here (or in the Orbit Gizmo Cube) changes it in both add-ons")

    def draw(self, context):
        """Dibuja la ventana de Preferencias del addon."""
        import rna_keymap_ui
        layout = self.layout
        layout.prop(self, "theme")
        layout.prop(self, "sync_theme")
        layout.label(text="Language: Edit > Preferences > Interface > Translation", icon='WORLD')
        box = layout.box()
        box.label(text="Dimension field key", icon='KEYINGSET')
        box.label(text="While drawing, this key (Tab by default) cycles the measurements: length, angle, radius, width, height.")
        kc = context.window_manager.keyconfigs.addon
        km = kc.keymaps.get(constants.KEYMAP_NAME) if kc else None
        found = False
        if km:
            for kmi in km.keymap_items:
                if kmi.idname == constants.KEY_OP:
                    rna_keymap_ui.draw_kmi([], kc, km, kmi, box, 0)
                    found = True
        if not found:
            box.label(text="Keymap not available. Disable and enable the add-on.", icon='ERROR')
        box = layout.box()
        box.label(text="Commands (empty = no key; click a field and press the key you want)", icon='KEYINGSET')
        from ..core import commands
        labels = dict(commands.all_commands())
        col = box.column(align=True)
        if km:
            for kmi in km.keymap_items:
                if kmi.idname == constants.CMD_OP:
                    row = col.row(align=True)
                    row.prop(kmi, "active", text="")
                    row.label(text=labels.get(kmi.properties.cmd, kmi.properties.cmd))
                    row.prop(kmi, "type", text="", full_event=True)
        layout.label(text="Tab never switches modes while a sketch is open. Ctrl+Z / Ctrl+Shift+Z undo and redo inside the sketch.")
