# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Operador 'falso' que solo existe para que la tecla de las medidas aparezca en Preferencias."""

from __future__ import annotations

import bpy

from ...core import constants as C


class ARCH_OT_dim_field(bpy.types.Operator):
    """Placeholder that makes the dimension-field key appear in Preferences > Keymap. The sketch session reads this key"""
    bl_idname = C.KEY_OP
    bl_label = "Next Dimension Field"
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return False

    def execute(self, context):
        return {'CANCELLED'}
