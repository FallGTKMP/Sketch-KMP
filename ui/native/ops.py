# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Operadores que usan los menús, pie menus y botones nativos. Cada uno llama a la misma función que antes usaba la
interfaz dibujada (commands.run, pie_action, pbox_press, dialog_action), así el comportamiento no cambia."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ...core import session


def _redraw(S):
    try:
        S.area.tag_redraw()
    except Exception:
        pass


class _SessionOp:
    @classmethod
    def poll(cls, context):
        return session.S is not None


class ARCH_OT_cmd(_SessionOp, bpy.types.Operator):
    """Run a sketch command"""
    bl_idname = "architect.cmd"
    bl_label = "Sketch Command"
    bl_options = {'INTERNAL'}

    cmd: StringProperty(options={'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        from ...core import commands
        return dict(commands.all_commands()).get(properties.cmd, cls.__doc__)

    def execute(self, context):
        from ...tools.actions.commands import run
        S = session.S
        if S.dialog:
            return {'CANCELLED'}
        run(S, self.cmd)
        return {'FINISHED'}


class ARCH_OT_pie(_SessionOp, bpy.types.Operator):
    """Choose this option"""
    bl_idname = "architect.pie"
    bl_label = "Sketch Option"
    bl_options = {'INTERNAL'}

    pid: StringProperty(options={'SKIP_SAVE'})
    tip: StringProperty(options={'SKIP_SAVE', 'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        return properties.tip or cls.__doc__

    def execute(self, context):
        from ...tools.actions.pie_menu import pie_action
        S = session.S
        pie_action(S, self.pid)
        _redraw(S)
        return {'FINISHED'}


class ARCH_OT_pbox(_SessionOp, bpy.types.Operator):
    """Option of the active sketch tool"""
    bl_idname = "architect.pbox"
    bl_label = "Tool Option"
    bl_options = {'INTERNAL'}

    name: StringProperty(options={'SKIP_SAVE'})

    def execute(self, context):
        from ...tools.actions.modify_action import pbox_press
        S = session.S
        if not S.pbox:
            return {'CANCELLED'}
        pbox_press(S, self.name)
        _redraw(S)
        return {'FINISHED'}


class ARCH_OT_dialog(_SessionOp, bpy.types.Operator):
    """Choose how to continue"""
    bl_idname = "architect.dialog"
    bl_label = "Sketch Choice"
    bl_options = {'INTERNAL'}

    bid: StringProperty(options={'SKIP_SAVE'})
    tip: StringProperty(options={'SKIP_SAVE', 'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        return properties.tip or cls.__doc__

    def execute(self, context):
        S = session.S
        if not S.dialog:
            return {'CANCELLED'}
        S.dialog_choice = self.bid          # la sesión lo aplica en su siguiente evento (allí puede cerrarse)
        _redraw(S)
        return {'FINISHED'}


class ARCH_OT_span_segments(_SessionOp, bpy.types.Operator):
    """Segments of one curve of the selected spline (radius and points do not change)"""
    bl_idname = "architect.span_segments"
    bl_label = "Curve Segments"
    bl_options = {'INTERNAL'}

    curve: IntProperty(options={'SKIP_SAVE'})
    delta: IntProperty(default=0, options={'SKIP_SAVE'})
    type: BoolProperty(default=False, options={'SKIP_SAVE'})

    def execute(self, context):
        S = session.S
        eid = next((e for e in S.sel if e in S.sketch.ents and S.sketch.ents[e]["t"] == "S"), None)
        if eid is None:
            return {'CANCELLED'}
        counts = S.sketch.spline_counts(eid)
        if not 0 <= self.curve < len(counts):
            return {'CANCELLED'}
        S.seg_eid, S.seg_curve = eid, self.curve                # se resalta sobre la spline
        if self.delta:
            S.set_span_segments(eid, self.curve, max(1, counts[self.curve] + self.delta))
        elif self.type:                                         # escribir el valor: se ve en la cabecera, Enter lo aplica
            S.edit_seg, S.field, S.buf = True, 0, ""
        _redraw(S)
        return {'FINISHED'}


class ARCH_OT_start_sketch(bpy.types.Operator):
    """Start a new sketch of this type"""
    bl_idname = "architect.start_sketch"
    bl_label = "New Sketch"
    bl_options = {'INTERNAL'}

    sketch_type: StringProperty(default="DISCRETE", options={'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return session.S is None and context.area is not None and context.area.type == 'VIEW_3D'

    @classmethod
    def description(cls, context, properties):
        from ...core import modes
        return modes.INFO.get(modes.valid(properties.sketch_type), ("", cls.__doc__))[1]

    def invoke(self, context, event):
        return bpy.ops.architect.sketch('INVOKE_DEFAULT', sketch_type=self.sketch_type, plane_ring=True)


classes = (ARCH_OT_cmd, ARCH_OT_pie, ARCH_OT_pbox, ARCH_OT_dialog, ARCH_OT_span_segments, ARCH_OT_start_sketch)
