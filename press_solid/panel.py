# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Panel 'Press Solid' (barra lateral, pestaña Sketch KMP): aparece al elegir un sólido. USA BLENDER."""

from __future__ import annotations

import bpy

from ..core import session
from ..i18n import UI
from .build import is_solid


class ARCH_PT_press_solid(bpy.types.Panel):
    bl_label = "Press Solid"
    bl_idname = "ARCH_PT_press_solid"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"

    @classmethod
    def poll(cls, context):
        return session.S is None and is_solid(context.active_object)

    def draw(self, context):
        ob = context.active_object
        k = ob.kmp_solid
        col = UI(self.layout).column(align=True)
        col.prop(k, "mode")
        col.prop(k, "depth")
        if k.mode == "TWO":
            col.prop(k, "depth2")
        col.operator("architect.press_solid_flip", icon='ARROW_LEFTRIGHT')
        col.prop(k, "smooth")
        UI(self.layout).operator("architect.press_solid_edit", icon='MOD_SOLIDIFY')
        box = UI(self.layout).box()
        box.label(text="Solid edges (optional; combine them)")
        for title, kinds in (("Start edge (sketch side)", (("chamfer", "Chamfer"), ("fillet", "Fillet"), ("arc", "Arc Chamfer"))),
                             ("End edge (far side)", (("fchamfer", "End Chamfer"), ("ffillet", "End Fillet")))):
            box.label(text=title)
            for kind, label in kinds:
                box.prop(k, kind + "_on", text=label, toggle=True)
                if getattr(k, kind + "_on"):
                    sub = box.column(align=True)
                    sub.prop(k, kind + "_width")
                    sub.prop(k, kind + "_segments")
                    if kind == "arc":
                        sub.prop(k, "arc_profile")
        col = UI(self.layout).column(align=True)
        col.label(text="Edit Sketch changes the solid live")
        col.separator()
        col.operator("architect.sketch", text="Edit Sketch", icon='EDITMODE_HLT').edit = True
        src = k.source
        hidden = True
        if src is not None:
            try:
                hidden = src.hide_get()
            except RuntimeError:
                pass
        col.operator("architect.press_solid_sketch_vis", text="Show Sketch" if hidden else "Hide Sketch",
                     icon='HIDE_ON' if hidden else 'HIDE_OFF')
        col.operator("architect.press_solid_apply", icon='CHECKMARK')
