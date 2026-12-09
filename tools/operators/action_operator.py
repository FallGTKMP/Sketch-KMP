# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Botones de acción: finalizar, salir y borrar lo seleccionado."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from ...core import session


class ARCH_OT_action(bpy.types.Operator):
    """Sketch actions"""
    bl_idname = "architect.action"
    bl_label = "Action"
    bl_options = {'INTERNAL'}
    action: EnumProperty(items=[('FINISH', "Finish", "Finish the sketch (asks for confirmation)"),
                                ('CANCEL', "Exit", "Exit without finishing (asks for confirmation)"),
                                ('DELETE', "Delete", "Delete the selected elements")])

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def execute(self, context):
        """Ejecuta la acción elegida (finalizar, salir o borrar)."""
        S = session.S
        if S.dialog:
            return {'CANCELLED'}
        if self.action == 'FINISH' and S.stage == 'DRAW':
            S.dialog = 'FINISH'
        elif self.action == 'CANCEL':
            S.dialog = 'CANCEL'
        elif self.action == 'DELETE':
            ids = [e for e in S.sel if e in S.sketch.ents]
            S.select(set())
            if ids:
                S.commit(lambda sk: [sk.delete_entity(e) for e in ids if e in sk.ents])
        S.area.tag_redraw()
        return {'FINISHED'}
