# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Operador 'falso' de los comandos: solo existe para que cada tecla se pueda reasignar en el keymap."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from ...core import constants as C


class ARCH_OT_command(bpy.types.Operator):
    """Sketch command key. The open sketch reads these keys"""
    bl_idname = C.CMD_OP
    bl_label = "Sketch Command"
    bl_options = {'INTERNAL'}
    cmd: StringProperty(default="")

    @classmethod
    def poll(cls, context):
        return False

    def execute(self, context):
        return {'CANCELLED'}
