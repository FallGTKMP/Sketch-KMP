# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Preferencias del addon (Edit > Preferences > Add-ons > Sketch KMP)."""

from __future__ import annotations

from .. import i18n
from ..i18n import UI
import bpy
from bpy.props import FloatVectorProperty, BoolProperty, EnumProperty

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


def _on_icons(self, context):
    """Cambia el estilo de los iconos de la cinta y el anillo."""
    from ..ui import live_icons
    live_icons.STYLE[0] = self.icon_style
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    except Exception:
        pass


def _on_cons_col(self, context):
    """Color del cuadrito de hover/selección de las restricciones."""
    from ..ui import live_icons
    live_icons.CONS_SEL[0] = tuple(self.cons_highlight)
    _on_icons(self, context)


def _on_anim(self, context):
    """Enciende o apaga las animaciones de la cinta y el anillo."""
    from ..ui import anim
    anim.ENABLED[0] = bool(self.ui_animations)


def _on_language(self, context):
    """Idioma de la cinta, anillos, ventanas y paneles (y el mismo en el Orbit Gizmo Cube si está sincronizado)."""
    from .. import i18n
    i18n.set_language(self.language)
    i18n.redraw_all()
    i18n.push_language(self, ("OGC_Preferences",))


class ARCH_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__.rpartition(".")[0]    # el nombre del addon completo

    theme: EnumProperty(name="Theme", description="Colors of the ribbon and side bars", items=theme.THEME_ITEMS, default="KMP", update=_on_theme)
    icon_style: EnumProperty(name="Icon style", default="FUSION", update=_on_icons, items=[
        ("FUSION", "Blender x FreeCAD", "Animated icons, each button with its own color (Blender orange/blue + FreeCAD red/yellow/green)"),
        ("THEME", "Theme accent", "Animated icons in the accent color of the theme"),
        ("CLASSIC", "Classic", "The previous PNG icons, without animation")])
    cons_highlight: FloatVectorProperty(name="Constraint highlight", subtype='COLOR', size=3, min=0.0, max=1.0,
                                        default=(0.80, 0.22, 0.22), update=_on_cons_col,
                                        description="Hover/selection square of the constraint buttons (red, the classic)")
    ui_animations: BoolProperty(name="UI animations", default=True, update=_on_anim,
                                description="Ribbon and ring move smoothly (glow, sliding marker, bubbles). Off = instant, lighter")
    language: EnumProperty(name="Language", default="EN", update=_on_language,
                           items=i18n.enum_items(),
                           description="Language of the ribbon, rings, windows and panels of Sketch KMP")
    sync_language: BoolProperty(name="Sync language with Orbit Gizmo Cube", default=True,
                                description="Changing the language here (or in the Orbit Gizmo Cube) changes it in both add-ons")
    sync_theme: BoolProperty(name="Sync theme with Orbit Gizmo Cube", default=True,
                             description="Changing the theme here (or in the Orbit Gizmo Cube) changes it in both add-ons")

    def draw(self, context):
        """Dibuja la ventana de Preferencias del addon."""
        import rna_keymap_ui
        layout = UI(self.layout)
        row = layout.row(align=True)
        row.prop(self, "language", icon='WORLD')
        row.prop(self, "sync_language", text="", icon='LINKED' if self.sync_language else 'UNLINKED')
        layout.prop(self, "theme")
        layout.prop(self, "sync_theme")
        layout.prop(self, "icon_style")
        layout.prop(self, "cons_highlight")
        layout.prop(self, "ui_animations")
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
