# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Botón de la barra lateral: elegir herramienta."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from ...core import session


class ARCH_OT_tool(bpy.types.Operator):
    """Choose a sketch tool"""
    bl_idname = "architect.tool"
    bl_label = "Tool"
    bl_options = {'INTERNAL'}
    tool: EnumProperty(items=[(t, t.title(), "") for t in ("SELECT", "SELECT_CONS", "SELECT_DIMS", "SELECT_SPEC", "PROJECT", "FILLET", "UNFILLET", "MIRROR_SYNC", "RECTANGULAR", "CIRCULAR", "EDIT_ARRAY", "OFFSET", "MIRROR", "LINE", "RECTANGLE", "CIRCLE", "ARC",
                                                          "POLYGON", "POINT", "TRIM", "MOVE", "ROTATE", "SCALE", "DIMENSION")])

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def execute(self, context):
        """Activa la herramienta del botón."""
        S = session.S
        if S.stage == 'DRAW' and not S.dialog:
            S.set_tool(self.tool)
            S.msg = ""
            S.area.tag_redraw()
        return {'FINISHED'}
