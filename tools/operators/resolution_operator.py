# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Aplicar la resolución de curvas a un objeto sketch ya creado."""

from __future__ import annotations

import bpy

from ...core import constants as C
from ...tools import finish as build


class ARCH_OT_apply_resolution(bpy.types.Operator):
    """Set the default curve resolution on the active sketch object (radius, centers and dimensions stay exact)"""
    bl_idname = "architect.apply_resolution"
    bl_label = "Apply Resolution to Object"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob is not None and C.OBJ_PROP in ob and ob.mode == 'OBJECT'

    def execute(self, context):
        """Aplica la resolución al objeto sketch activo."""
        ob = context.active_object
        sk = build.load(ob)
        sk.res = getattr(context.window_manager, C.PROP).resolution
        sk.reset_segments()
        build.rebuild(ob, sk)
        return {'FINISHED'}
