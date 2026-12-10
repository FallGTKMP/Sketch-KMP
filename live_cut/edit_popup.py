# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""EDIT BOOLEAN: ventana emergente nativa con los ajustes del corte vivo (operación, profundidad y biseles).
Sale al terminar un corte y con el botón 'Edit Boolean'. Muestra lo mismo que el panel 'Live Boolean'. USA BLENDER."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty


class ARCH_OT_live_cut_edit(bpy.types.Operator):
    """Edit Boolean: operation (Difference, Slice...), depth and optional chamfer / fillet / arc chamfer on the edge of the cut"""
    bl_idname = "architect.live_cut_edit"
    bl_label = "Edit Boolean"
    bl_options = {'REGISTER', 'UNDO'}

    cut_name: StringProperty(options={'SKIP_SAVE', 'HIDDEN'})  # vacío: el cortador de lo seleccionado

    @staticmethod
    def _cutter(context):
        """El cortador elegido, o el del objeto / sketch elegido (el cortador suele estar oculto)."""
        ob = context.active_object
        if ob is not None and getattr(ob, "kmp_cut", None) is not None and ob.kmp_cut.is_cutter:
            return ob
        from .visibility import cutters_for
        cs = cutters_for(context)
        if not cs and ob is not None:                          # el sketch de un corte: su cortador lo sigue
            cs = [o for o in bpy.data.objects if getattr(o, "kmp_cut", None) is not None and o.kmp_cut.is_cutter
                  and o.kmp_cut.source is ob]
        return cs[-1] if cs else None

    @classmethod
    def poll(cls, context):
        return cls._cutter(context) is not None

    def invoke(self, context, event):
        if not self.cut_name:
            self.cut_name = self._cutter(context).name
        return context.window_manager.invoke_popup(self, width=340)

    def draw(self, context):
        from .panel import draw_cut
        ob = bpy.data.objects.get(self.cut_name) or context.active_object
        if ob is None or getattr(ob, "kmp_cut", None) is None:
            self.layout.label(text="The cutter is gone")
            return
        self.layout.label(text="Edit Boolean: %s" % ob.name, icon='MOD_BOOLEAN', translate=False)
        draw_cut(self.layout, ob.kmp_cut, with_edit=False)

    def execute(self, context):
        return {'FINISHED'}
