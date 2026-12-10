# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Panel 'Live Boolean' (barra lateral, pestaña Sketch KMP): aparece al elegir un cortador. USA BLENDER."""

from __future__ import annotations

import bpy

from ..core import session


class ARCH_PT_live_cut(bpy.types.Panel):
    bl_label = "Live Boolean"
    bl_idname = "ARCH_PT_live_cut"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return session.S is None and ob is not None and getattr(ob, "kmp_cut", None) is not None and ob.kmp_cut.is_cutter

    def draw(self, context):
        draw_cut(self.layout, context.active_object.kmp_cut)


def draw_cut(layout, k, with_edit=True):
    """Ajustes del corte vivo (los usa el panel y la ventana Edit Boolean)."""
    col = layout.column(align=True)
    col.prop(k, "depth")
    col.operator("architect.live_cut_flip", icon='ARROW_LEFTRIGHT')
    col.prop(k, "mode")
    col.prop(k, "solver")
    col.prop(k, "show_cutter")
    if with_edit:
        layout.operator("architect.live_cut_edit", icon='MODIFIER')
    box = layout.box()
    box.label(text="Cut edges (optional; combine them)")
    for title, kinds in (("Mouth (where the cut starts)", (("chamfer", "Chamfer"), ("fillet", "Fillet"), ("arc", "Arc Chamfer"))),
                         ("Floor (where it ends)", (("fchamfer", "Floor Chamfer"), ("ffillet", "Floor Fillet")))):
        box.label(text=title)
        for kind, label in kinds:
            box.prop(k, kind + "_on", text=label, toggle=True)
            if getattr(k, kind + "_on"):
                sub = box.column(align=True)
                sub.prop(k, kind + "_width")
                sub.prop(k, kind + "_segments")
                if kind == "arc":
                    sub.prop(k, "arc_profile")
    if with_edit:
        col = layout.column(align=True)
        col.label(text="Edit Sketch changes the cut live")
        col.separator()
        col.operator("architect.sketch", text="Edit Sketch", icon='EDITMODE_HLT').edit = True
        col.operator("architect.live_cut_apply", icon='CHECKMARK')
